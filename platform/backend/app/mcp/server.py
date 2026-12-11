"""MCP 服务实例：FastMCP 单例，工具在 app/mcp/tools/ 下注册。

工具模块在 import 时通过 @mcp_server.tool() 装饰器注册；这里显式 import 它们，
确保 mcp_server 被 import 时工具已就绪。
"""
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

# 服务实例。工具通过 @mcp_server.tool() 注册；main.py 用 streamable_http_app() 挂载到 /mcp。
# 这是由主应用 API Key/JWT 鉴权的远程 API，不是绑定本机浏览器的 MCP；部署 Host 可为 IP 或域名，
# 因此关闭 SDK 的本机 Host 白名单，鉴权仍统一由 main.py 的 mcp_auth 中间件执行。
mcp_server = FastMCP(
    "fin-api-test",
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)

# 导入工具模块触发注册（放在 mcp_server 定义之后，避免循环 import）
from .tools import apis, datasets, executions, projects, testcases  # noqa: E402,F401
