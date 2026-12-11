"""dataset MCP 工具：数据集的查询、新建、修改、删除。

粗粒度 + action 分发 + 具名字段。工具内部只调现有 crud/service，不复制业务逻辑。
"""
import json
from typing import Any

from app import crud, database, models
from app.mcp.auth import get_mcp_user
from app.mcp.server import mcp_server
from app.services import dataset_service as svc


def _to_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def _serialize_dataset(ds: models.DataSet) -> dict:
    return {
        "id": ds.id,
        "project_id": ds.project_id,
        "case_id": ds.case_id,
        "name": ds.name,
        "description": ds.description,
        "bound": ds.bound,
    }


@mcp_server.tool()
def dataset(
    action: str,
    dataset_id: int | None = None,
    project_id: int | None = None,
    case_id: int | None = None,
    name: str | None = None,
    description: str | None = None,
) -> str:
    """操作数据集。action 取值：
    - list：列出数据集（可选 project_id / case_id 过滤）
    - get：按 dataset_id 查单个数据集
    - create：新建数据集（需 project_id、case_id、name；可选 description）
    - update：修改数据集（需 dataset_id；可选 name、description）
    - delete：删除数据集（需 dataset_id）

    返回 JSON 字符串。
    """
    db = database.SessionLocal()
    try:
        user = get_mcp_user()
        if dataset_id is None and action in ("get", "update", "delete"):
            return _to_json({"error": f"action {action} 需要 dataset_id"})

        if action == "list":
            # 数据集按用例维度隔离：须指定 project_id 或 case_id 之一
            if project_id is None and case_id is None:
                return _to_json({"error": "list 需要 project_id 或 case_id"})
            q = db.query(models.DataSet)
            if case_id is not None:
                q = q.filter(models.DataSet.case_id == case_id)
            elif project_id is not None:
                q = q.filter(models.DataSet.project_id == project_id)
            objs = q.order_by(models.DataSet.id.desc()).all()
            return _to_json([_serialize_dataset(d) for d in objs])

        if action == "get":
            obj = crud.get_dataset(db, dataset_id)  # type: ignore[arg-type]
            if not obj:
                return _to_json({"error": f"数据集不存在: {dataset_id}"})
            return _to_json(_serialize_dataset(obj))

        if action == "create":
            if project_id is None or case_id is None or name is None:
                return _to_json({"error": "create 需要 project_id、case_id 和 name"})
            case = crud.get_testcase(db, case_id)
            if not case:
                return _to_json({"error": f"用例不存在: {case_id}"})
            try:
                obj = svc.create_dataset(db, project_id, name, user.id,
                                         description=description, case_id=case_id)
            except ValueError as e:
                return _to_json({"error": str(e)})
            crud.log_operation(db, user, "create", "dataset", obj.id, obj.name)
            return _to_json(_serialize_dataset(obj))

        if action == "update":
            try:
                obj = svc.update_dataset(db, dataset_id, name=name, description=description)  # type: ignore[arg-type]
            except ValueError as e:
                return _to_json({"error": str(e)})
            crud.log_operation(db, user, "update", "dataset", obj.id, obj.name)
            return _to_json(_serialize_dataset(obj))

        if action == "delete":
            try:
                svc.delete_dataset(db, dataset_id)  # type: ignore[arg-type]
            except ValueError as e:
                return _to_json({"error": str(e)})
            crud.log_operation(db, user, "delete", "dataset", dataset_id, "")
            return _to_json({"message": "已删除", "id": dataset_id})

        return _to_json({"error": f"未知 action: {action}"})
    finally:
        db.close()
