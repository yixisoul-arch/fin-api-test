"""MCP（Model Context Protocol）访问层：让 AI 客户端通过 /mcp 端点操作测试平台。

能力：用例（testcase）、数据集（dataset）、执行（execution）的增删改查与运行/终止。
鉴权复用现有 X-API-Key / Bearer fin_* 双通道；工具内部只调用现有 crud/service，
不复制业务逻辑（架构约束：mcp 与 router 同层，只向下依赖 services/crud）。
"""
from .server import mcp_server

__all__ = ["mcp_server"]
