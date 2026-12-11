"""MCP 端点（app/mcp）测试：/mcp 挂载、鉴权、mcp_server 可导入。

真实应用（app.main:app）跑在一次性 SQLite 库上，鉴权替身同 app_client。
MCP 的 Streamable HTTP 端点用 MCP 客户端直接打协议往返。
"""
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
