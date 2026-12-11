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
    instructions=(
        "核心资源关系：API 归属项目。测试用例有自己的原生 project_id，节点通过 api_id 引用 API，"
        "或通过 referenced_case_id 引用单节点接口用例；用例依赖其他项目 API 时，可能在多个项目视角可见，"
        "但结果中的 project_id 仍表示用例原生归属。数据集通过 case_id 归属用例；bound 表示默认运行选择，"
        "testcase.run 显式传 dataset_id 只覆盖本次运行。运行返回 execution_id，查询时作为 execution.get 的 exec_id。"
        "数据行、节点请求数据和默认数据集绑定需在平台页面配置。删除前先说明影响范围并等待用户明确确认。"
    ),
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)

# 导入工具模块触发注册（放在 mcp_server 定义之后，避免循环 import）
from .tools import apis, datasets, executions, projects, testcases  # noqa: E402,F401
