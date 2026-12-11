"""execution MCP 工具：查询执行结果、终止执行。

粗粒度 + action 分发 + 具名字段。terminate 复用下沉后的
execution_launcher.terminate_execution（与路由同源）。
"""
import json
from typing import Any

from app import crud, database, models
from app.mcp.auth import get_mcp_user
from app.mcp.server import mcp_server
from app.services import execution_launcher


def _to_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def _serialize_execution(exc: models.ExecutionRecord) -> dict:
    return {
        "id": exc.id,
        "case_id": exc.case_id,
        "status": exc.status,
        "trigger_type": exc.trigger_type,
        "started_at": str(exc.started_at) if exc.started_at else None,
        "ended_at": str(exc.ended_at) if exc.ended_at else None,
        "summary": exc.summary,
        "dataset_id": exc.dataset_id,
    }


@mcp_server.tool()
def execution(action: str, exec_id: int | None = None) -> str:
    """查询或终止一次执行。action 取值：
    - get：按 exec_id 查执行状态与结果（status 为 running/success/failed/terminated）
    - terminate：按 exec_id 终止执行（仅运行中可终止，同方案 running 记录连带终止）

    返回 JSON 字符串。
    """
    db = database.SessionLocal()
    try:
        user = get_mcp_user()
        if exec_id is None:
            return _to_json({"error": "action 需要 exec_id"})

        if action == "get":
            obj = crud.get_execution(db, exec_id)
            if not obj:
                return _to_json({"error": f"执行记录不存在: {exec_id}"})
            crud.fill_audit_names(db, obj)
            crud.fill_exec_names(db, obj)
            return _to_json(_serialize_execution(obj))

        if action == "terminate":
            try:
                obj = execution_launcher.terminate_execution(db, exec_id, user.username)
            except ValueError as e:
                return _to_json({"error": str(e)})
            return _to_json(_serialize_execution(obj))

        return _to_json({"error": f"未知 action: {action}"})
    finally:
        db.close()
