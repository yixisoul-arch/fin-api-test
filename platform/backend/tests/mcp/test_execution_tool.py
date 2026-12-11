"""execution MCP 工具的测试：get / terminate 两个 action。

terminate 直接调下沉后的 execution_launcher.terminate_execution，不触发后台线程。
"""
import json

import pytest

from app.mcp.auth import set_mcp_user


def _call(action, **kwargs):
    import asyncio
    from app.mcp import mcp_server

    args = {"action": action, **kwargs}
    result = asyncio.run(mcp_server.call_tool("execution", args))
    content = result[0][0]
    text = content.text if hasattr(content, "text") else str(content)
    return json.loads(text)


@pytest.fixture()
def mcp_user(app_client):
    set_mcp_user(app_client.user)
    return app_client.user


def _make_execution(app_client, status="running"):
    """直接写库造一条执行记录（无路由可达执行记录，同现有测试口径）。"""
    from app import models
    with app_client.factory() as db:
        rec = models.ExecutionRecord(case_id=None, status=status, created_by=app_client.user.id)
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec.id


def test_execution_tool_listed():
    import asyncio
    from app.mcp import mcp_server

    tools = asyncio.run(mcp_server.list_tools())
    names = [t.name for t in tools]
    assert "execution" in names


def test_get_missing_execution(app_client, mcp_user):
    result = _call("get", exec_id=99999)
    assert "error" in result


def test_get_running_execution(app_client, mcp_user):
    exec_id = _make_execution(app_client, status="running")
    result = _call("get", exec_id=exec_id)
    assert result["status"] == "running"


def test_terminate_running_execution(app_client, mcp_user):
    exec_id = _make_execution(app_client, status="running")
    result = _call("terminate", exec_id=exec_id)
    assert result["status"] == "terminated"


def test_terminate_non_running(app_client, mcp_user):
    exec_id = _make_execution(app_client, status="failed")
    result = _call("terminate", exec_id=exec_id)
    assert "error" in result
