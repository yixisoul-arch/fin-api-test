## Context

fin-api-test 是 FastAPI + Python 3.12 应用，分层为 routers → services → crud → models。现有鉴权双通道在 `app/auth.get_current_user`。本 change 引入 MCP 能力的地基，不实现具体工具（由后续 change 承担）。参见 proposal.md - Why。

## Goals / Non-Goals

**Goals:**
- 用官方 `mcp` SDK（`mcp.server.fastmcp.FastMCP`）提供 Streamable HTTP 端点
- 复用现有鉴权，MCP 与 REST 同通道
- 保持 `/mcp` 独立于 `/api`

**Non-Goals:**
- 不实现任何具体工具（testcase/dataset/execution）
- 不改动现有 REST 路由、鉴权逻辑、DB 会话

## Decisions

- **选型**：官方 `mcp` Python SDK（`mcp>=1.8.0`，Streamable HTTP 官方支持起点）。备选：自研 MCP 协议实现（工作量大、易错，弃）；`fastmcp` 独立包（本质同一 SDK，弃）。
- **挂载方式**：`mcp_server.mount(app, path="/mcp")` 或等价 API，将 FastMCP 挂到现有 FastAPI app。备选：独立进程监听（多一个服务要维护，弃）。
- **鉴权**：封装 `get_mcp_user` 依赖，内部复用 `app.auth.get_current_user`，不复制鉴权逻辑。

## Risks / Trade-offs

- [风险] `mcp` 依赖与现有 starlette/fastapi 版本冲突 → 缓解：锁文件体检脚本 `scripts/check_lock.py` 复验；启动时报错不静默降级
- [风险] FastMCP mount 与现有中间件/异常处理器交互未预知 → 缓解：集成测试覆盖 401 与协议往返

## Migration Plan

- 加依赖 → 重跑锁文件 → 部署时 `pip install` 更新。无数据迁移。
