"""project MCP 工具：项目的查询、新建、修改、删除。

粗粒度 + action 分发 + 具名字段。工具内部只调现有 crud / service，不复制业务逻辑。
删除复用 deletion_service.delete_project（连带清理项目全部子数据 + 跨项目引用保护）。
"""
import json
from typing import Any

from app import crud, database, models, schemas
from app.core.errors import ResourceInUseError
from app.mcp.auth import get_mcp_user
from app.mcp.server import mcp_server
from app.services import deletion_service
from app.services.file_helpers import remove_physical_files
from app.services.scheduler import scheduler_service


def _to_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def _err(msg: str) -> str:
    return _to_json({"error": msg})


def _serialize_project(project: models.Project) -> dict:
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "sort_order": project.sort_order,
    }


@mcp_server.tool()
def project(
    action: str,
    project_id: int | None = None,
    name: str | None = None,
    description: str | None = None,
) -> str:
    """操作项目。action 取值：
    - list：列出项目
    - get：按 project_id 查单个项目
    - create：新建项目（需 name；可选 description）
    - update：修改项目（需 project_id；可选 name、description）
    - delete：删除项目（需 project_id；连带清理项目全部子数据，被其它项目用例引用时拒绝）

    返回 JSON 字符串。
    """
    db = database.SessionLocal()
    try:
        user = get_mcp_user()

        if action == "list":
            objs = crud.list_projects(db, None, None)
            crud.fill_audit_names_batch(db, objs)
            return _to_json([_serialize_project(o) for o in objs])

        if action == "get":
            if project_id is None:
                return _err("get 需要 project_id")
            obj = crud.get_project(db, project_id)
            if not obj:
                return _err(f"项目不存在: {project_id}")
            crud.fill_audit_names(db, obj)
            return _to_json(_serialize_project(obj))

        if action == "create":
            if name is None:
                return _err("create 需要 name")
            create_data = schemas.ProjectCreate(name=name, description=description)
            obj = crud.create_project(db, create_data, user.id)
            crud.fill_audit_names(db, obj)
            crud.log_operation(db, user, "create", "project", obj.id, obj.name)
            return _to_json(_serialize_project(obj))

        if action == "update":
            if project_id is None:
                return _err("update 需要 project_id")
            obj = crud.get_project(db, project_id)
            if not obj:
                return _err(f"项目不存在: {project_id}")
            # 只把用户显式传入的字段放进 ProjectUpdate（未传字段不更新）
            update_kwargs: dict[str, Any] = {}
            if name is not None:
                update_kwargs["name"] = name
            if description is not None:
                update_kwargs["description"] = description
            update_data = schemas.ProjectUpdate(**update_kwargs)
            obj = crud.update_project(db, obj, update_data, user.id)
            crud.fill_audit_names(db, obj)
            crud.log_operation(db, user, "update", "project", obj.id, obj.name)
            return _to_json(_serialize_project(obj))

        if action == "delete":
            if project_id is None:
                return _err("delete 需要 project_id")
            obj = crud.get_project(db, project_id)
            if not obj:
                return _err(f"项目不存在: {project_id}")
            project_name = obj.name
            try:
                result = deletion_service.delete_project(db, obj)
            except ResourceInUseError as e:
                return _err(e.message)
            # 数据库已提交；下面两步不属于事务，失败只影响清理（与路由同口径）
            for schedule_id in result.schedule_ids:
                scheduler_service.remove(schedule_id)
            remove_physical_files(result.orphan_files)
            crud.log_operation(db, user, "delete", "project", project_id, project_name)
            return _to_json({"message": "已删除", "id": project_id})

        return _err(f"未知 action: {action}")
    finally:
        db.close()
