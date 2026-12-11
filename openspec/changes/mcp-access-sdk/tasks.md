## 1. 依赖与骨架

- [x] 1.1 在 `platform/backend/requirements.txt` 新增 `mcp>=1.8.0`，并运行 `python scripts/check_lock.py` 重新生成锁文件；验证：锁文件更新、`pip install` 后 `python -c "import mcp"` 成功
- [x] 1.2 新建 `app/mcp/__init__.py` 与 `app/mcp/server.py`，创建 `FastMCP("fin-api-test")` 实例并导出 `mcp_server`；验证：`python -c "from app.mcp import mcp_server"` 成功

## 2. 鉴权依赖

- [x] 2.1 新建 `app/mcp/auth.py`，封装 `get_mcp_user` 依赖，内部复用 `app.auth.get_current_user`；验证：无凭证请求返回 401（测试见 3.1）

## 3. 挂载与测试

- [x] 3.1 在 `app/main.py` 挂载 `/mcp`（`mcp_server.mount(app, path="/mcp")`）；验证：启动后 `curl /mcp` 返回 MCP 协议响应非 404
- [x] 3.2 新增 `tests/mcp/conftest.py` 与 `tests/mcp/test_endpoint.py`，覆盖端点可达 + 鉴权 401 用例（TDD：先写测试见红再实现）；验证：`pytest tests/mcp -q` 通过
- [x] 3.3 确认 `tests/test_architecture.py` 未因新增 `app/mcp/` 违反依赖方向；验证：`pytest tests/test_architecture.py -q` 通过
