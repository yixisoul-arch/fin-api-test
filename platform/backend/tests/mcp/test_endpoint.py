"""MCP 端点（app/mcp）测试：/mcp 挂载、鉴权、mcp_server 可导入。

真实应用（app.main:app）跑在一次性 SQLite 库上，鉴权替身同 app_client。
协议测试走完整 startup → Streamable HTTP initialize → tools/list → shutdown。
"""
import json

import pytest


def test_mcp_server_importable():
    """app.mcp.mcp_server 可导入，返回 FastMCP 实例。"""
    from app.mcp import mcp_server

    assert mcp_server is not None
    assert hasattr(mcp_server, "name")


def test_mcp_endpoint_not_404(app_client):
    """/mcp 端点已挂载，不是 404。"""
    # 先不带鉴权，验证路由存在（401 也算「路由存在」）
    resp = app_client.client.get("/mcp")
    assert resp.status_code != 404, f"/mcp 未挂载：{resp.status_code}"


def test_mcp_endpoint_requires_auth(app_client):
    """无鉴权凭证访问 /mcp 应被拒绝（401）。"""
    resp = app_client.client.get("/mcp")
    assert resp.status_code == 401, f"无凭证应 401，实际 {resp.status_code}"


@pytest.fixture()
def mcp_client(app_client, monkeypatch):
    """启动真实应用，只替换外部环境和鉴权，保留 MCP 挂载及生命周期。"""
    from app import main as app_main

    monkeypatch.setattr(app_main, "resolve_user", lambda db, request: app_client.user)
    monkeypatch.setattr(app_main, "_check_config", lambda: None)
    monkeypatch.setattr(app_main, "_init_database", lambda: None)
    monkeypatch.setattr(app_main, "_check_schema", lambda: None)
    monkeypatch.setattr(app_main, "_ensure_default_admin", lambda: None)
    monkeypatch.setattr(app_main, "_cleanup_old_executions", lambda: None)
    monkeypatch.setattr(app_main, "_reconcile_running_executions", lambda: None)
    monkeypatch.setattr(app_main.scheduler_service, "start", lambda: None)
    monkeypatch.setattr(app_main.scheduler_service, "shutdown", lambda: None)
    return app_client.client


def _jsonrpc_result(response):
    """Streamable HTTP 默认以 SSE 返回 JSON-RPC；同时兼容 JSON 响应。"""
    assert response.status_code == 200, response.text
    if response.headers["content-type"].startswith("application/json"):
        payload = response.json()
    else:
        data = next(line[6:] for line in response.text.splitlines() if line.startswith("data: "))
        payload = json.loads(data)
    assert "error" not in payload, payload
    return payload["result"]


def test_mcp_streamable_http_initialize_and_list_tools(mcp_client):
    """公开 /mcp 可直接完成协议初始化，且 session manager 随应用启动。"""
    headers = {"Accept": "application/json, text/event-stream"}
    with mcp_client as client:
        initialized = client.post("/mcp", headers=headers, json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "endpoint-test", "version": "1.0"},
            },
        })
        result = _jsonrpc_result(initialized)
        assert result["serverInfo"]["name"] == "fin-api-test"
        assert "referenced_case_id" in result["instructions"]
        assert "case_id" in result["instructions"]
        assert "execution_id" in result["instructions"]
        headers["Mcp-Session-Id"] = initialized.headers["mcp-session-id"]

        ready = client.post("/mcp", headers=headers, json={
            "jsonrpc": "2.0", "method": "notifications/initialized",
        })
        assert ready.status_code == 202, ready.text

        tools = client.post("/mcp", headers=headers, json={
            "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {},
        })
        names = {tool["name"] for tool in _jsonrpc_result(tools)["tools"]}
        assert names == {"project", "api", "testcase", "dataset", "execution"}
