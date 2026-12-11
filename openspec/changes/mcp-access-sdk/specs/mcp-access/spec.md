## Purpose

为 fin-api-test 平台提供 MCP（Model Context Protocol）访问入口，让 AI 客户端能通过 `/mcp` 端点以 Streamable HTTP 协议接入并调用测试平台的能力。

## ADDED Requirements

### Requirement: MCP 端点挂载
系统 SHALL 在 `/mcp` 路径提供 MCP Streamable HTTP 端点，该端点独立于现有 `/api` 业务路由前缀。

#### Scenario: 端点可达
- **WHEN** 服务启动后客户端请求 `/mcp`
- **THEN** 返回 MCP 协议响应（而非 404）

#### Scenario: 端点独立于业务路由
- **WHEN** 客户端请求 `/mcp`
- **THEN** 该请求不走 `/api` 前缀的业务路由，不影响现有 REST 接口

### Requirement: MCP 请求鉴权
系统 SHALL 复用现有的双通道鉴权（`X-API-Key` 头或 `Authorization: Bearer fin_*`）对 MCP 请求进行认证，未携带有效凭证的请求 SHALL 被拒绝。

#### Scenario: 有效凭证通过
- **WHEN** 客户端携带有效的 `X-API-Key` 或 `Bearer fin_*` 凭证请求 MCP 工具
- **THEN** 请求被接受，返回对应工具结果

#### Scenario: 无凭证拒绝
- **WHEN** 客户端未携带任何鉴权凭证请求 MCP 工具
- **THEN** 返回 401，且响应不含堆栈/SQL 等内部信息

### Requirement: MCP 服务实例可导入
系统 SHALL 提供一个可被 `app.main` 挂载的 FastMCP 服务实例，后续工具通过该实例注册。

#### Scenario: 实例可导入
- **WHEN** 执行 `from app.mcp import mcp_server`
- **THEN** 成功导入并返回 FastMCP 实例，无导入错误
