"""testcase MCP 工具：用例的查询、新建、修改、删除与运行。

粗粒度 + action 分发 + 具名字段。工具内部只调现有 crud/service，不复制业务逻辑；
引用校验走 services/case_validation.py（与路由同源）。
"""
import json
from typing import Any

from fastapi import HTTPException

from app import crud, database, models, schemas
from app.mcp.auth import get_mcp_user
from app.mcp.server import mcp_server
from app.services import execution_launcher
from app.services.case_validation import validate_case_env, validate_node_envs, validate_node_refs
from app.services.dataset_service import ensure_case_dataset


def _to_json(obj: Any) -> str:
    """把 ORM 对象 / dict / list 序列化成 JSON 字符串（MCP 工具返回文本给 AI）。"""
    if isinstance(obj, (list, dict)):
        return json.dumps(obj, ensure_ascii=False, default=str)
    return json.dumps(obj.model_dump() if hasattr(obj, "model_dump") else obj,
                      ensure_ascii=False, default=str)


def _err(msg: str) -> str:
    """把校验/业务错误转成 JSON error 返回（AI 友好，不抛异常）。"""
    return _to_json({"error": msg})


def _serialize_case(case: models.TestCase) -> dict:
    """把用例 ORM 对象转成可 JSON 化的 dict（含节点配置、绑定数据集等）。"""
    return {
        "id": case.id,
        "project_id": case.project_id,
        "group_id": case.group_id,
        "name": case.name,
        "description": case.description,
        "env_id": case.env_id,
        "env_name": getattr(case, "env_name", None),
        "dag_config": case.dag_config,
        "node_configs": [
            {
                "node_id": nc.node_id,
                "api_id": nc.api_id,
                "referenced_case_id": nc.referenced_case_id,
                "post_extract": nc.post_extract,
                "assertions": nc.assertions,
                "wait_after_ms": nc.wait_after_ms,
                "env_id": nc.env_id,
            }
            for nc in (case.node_configs or [])
        ],
        "bound_dataset_ids": getattr(case, "bound_dataset_ids", []),
        "last_exec_status": getattr(case, "last_exec_status", None),
    }


@mcp_server.tool()
def testcase(
    action: str,
    case_id: int | None = None,
    project_id: int | None = None,
    group_id: int | None = None,
    name: str | None = None,
    description: str | None = None,
    env_id: int | None = None,
    dag_config: dict | None = None,
    node_configs: list | None = None,
    dataset_id: int | None = None,
) -> str:
    """操作用例。action 取值：
    - list：列出用例（可选 project_id 过滤；按项目视角返回原生属于该项目或引用其 API 的用例）
    - get：按 case_id 查单个用例
    - create：新建用例（需 name、project_id；可选 group_id、description、env_id、dag_config、node_configs）
    - update：修改用例（需 case_id；其余字段按需传）
    - delete：删除用例（需 case_id）
    - run：运行用例（需 case_id；可选 dataset_id），返回 execution_id

    node_configs 每个元素含 node_id、api_id、referenced_case_id（与 api_id 互斥，引用单节点接口用例）、
    post_extract、assertions、wait_after_ms、env_id。
    返回用例的 project_id 表示原生归属；list 不支持按 group_id 筛选。
    返回 JSON 字符串。
    """
    db = database.SessionLocal()
    try:
        user = get_mcp_user()
        if case_id is None and action in ("get", "update", "delete", "run"):
            return _err(f"action {action} 需要 case_id")
        if action == "list":
            objs = crud.list_testcases(db, project_id, None, None)
            crud.fill_audit_names_batch(db, objs)
            crud.fill_case_env_names(db, objs)
            crud.fill_involved_projects(db, objs)
            crud.fill_bound_datasets(db, objs)
            return _to_json([_serialize_case(o) for o in objs])

        if action == "get":
            obj = crud.get_testcase(db, case_id)  # type: ignore[arg-type]
            if not obj:
                return _to_json({"error": f"用例不存在: {case_id}"})
            crud.fill_audit_names(db, obj)
            crud.fill_case_env_names(db, obj)
            crud.fill_involved_projects(db, [obj])
            crud.fill_bound_datasets(db, [obj])
            return _to_json(_serialize_case(obj))

        if action == "create":
            if project_id is None or name is None:
                return _err("create 需要 project_id 和 name")
            create_data = schemas.TestCaseCreate(
                project_id=project_id,
                group_id=group_id,
                name=name,
                description=description,
                env_id=env_id,
                dag_config=dag_config or {"nodes": [], "edges": []},
                node_configs=node_configs or [],
            )
            try:
                validate_case_env(db, create_data)
                validate_node_envs(db, None, create_data)
                validate_node_refs(db, None, create_data)
            except HTTPException as e:
                return _err(e.detail)
            obj = crud.create_testcase(db, create_data, user.id)
            ensure_case_dataset(db, obj, user.id)
            crud.fill_audit_names(db, obj)
            crud.fill_case_env_names(db, obj)
            crud.fill_involved_projects(db, [obj])
            crud.fill_bound_datasets(db, [obj])
            crud.log_operation(db, user, "create", "testcase", obj.id, obj.name)
            return _to_json(_serialize_case(obj))

        if action == "update":
            obj = crud.get_testcase(db, case_id)  # type: ignore[arg-type]
            if not obj:
                return _to_json({"error": f"用例不存在: {case_id}"})
            update_data = schemas.TestCaseUpdate(
                group_id=group_id,
                name=name,
                description=description,
                env_id=env_id,
                dag_config=dag_config,
                node_configs=node_configs,
            )
            try:
                validate_case_env(db, update_data)
                validate_node_envs(db, obj, update_data)
                validate_node_refs(db, obj, update_data)
            except HTTPException as e:
                return _err(e.detail)
            obj = crud.update_testcase(db, obj, update_data, user.id)
            crud.fill_audit_names(db, obj)
            crud.fill_case_env_names(db, obj)
            crud.fill_involved_projects(db, [obj])
            crud.fill_bound_datasets(db, [obj])
            crud.log_operation(db, user, "update", "testcase", obj.id, obj.name)
            return _to_json(_serialize_case(obj))

        if action == "delete":
            obj = crud.get_testcase(db, case_id)  # type: ignore[arg-type]
            if not obj:
                return _to_json({"error": f"用例不存在: {case_id}"})
            refs = (db.query(models.TestCase.name)
                    .join(models.CaseNodeConfig, models.CaseNodeConfig.case_id == models.TestCase.id)
                    .filter(models.CaseNodeConfig.referenced_case_id == case_id)
                    .distinct().all())
            if refs:
                names = sorted({name for (name,) in refs})
                shown = names[:5]
                preview = "、".join(shown) + (f" 等 {len(names)} 个" if len(names) > 5 else "")
                return _err(f"用例「{obj.name}」被 {len(names)} 个用例的节点引用"
                            f"（{preview}），请先在这些用例的编排里移除对它的引用")
            crud.delete_testcase(db, obj)
            crud.log_operation(db, user, "delete", "testcase", obj.id, obj.name)
            return _to_json({"message": "已删除", "id": case_id})

        if action == "run":
            obj = crud.get_testcase(db, case_id)  # type: ignore[arg-type]
            if not obj:
                return _to_json({"error": f"用例不存在: {case_id}"})
            dataset_ids: list[int] | None
            if dataset_id is not None:
                dataset_ids = [dataset_id]
            else:
                bounds = crud.list_bound_datasets(db, obj.id)
                if not bounds:
                    return _to_json({"error": "用例未绑定数据集：请先在用例列表「绑定数据集」勾选"})
                if len(bounds) > 1:
                    return _to_json({"error": f"用例绑定了 {len(bounds)} 个数据集，单次执行请显式指定 dataset_id"})
                dataset_ids = [bounds[0].id]
            try:
                plan = execution_launcher.build_launch_plan(db, obj, user.id, dataset_ids=dataset_ids)
            except ValueError as e:
                return _to_json({"error": str(e)})
            execution_launcher.commit_launch([plan])
            return _to_json({"execution_id": plan.records[0].id})

        return _to_json({"error": f"未知 action: {action}"})
    finally:
        db.close()
