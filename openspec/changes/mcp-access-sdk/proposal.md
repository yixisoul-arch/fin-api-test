## Why

fin-api-test 平台的用例、数据集、执行能力目前只能通过 REST 接口和前端 UI 访问，AI（Claude/WorkBuddy 等）无法通过 MCP 直接操作。本批次为平台内嵌一个 MCP 端点，让 AI 能通过 MCP 操作测试资产。本 change 是批次的地基：接入 SDK 并挂载端点。

关联 Issue：#2；批次总览：#1

## What Changes

- 新增 `mcp>=1.8.0` 依赖，重跑锁文件检查
- 新建 `app/mcp/` 包：`__init__.py`、`server.py`（FastMCP 实例）、`auth.py`（复用现有鉴权的依赖）
- `app/main.py` 挂载 `/mcp` 端点（Streamable HTTP），独立于 `/api` 前缀
- 复用现有 `X-API-Key` / `Bearer fin_*` 双通道鉴权，零新增鉴权逻辑

## Capabilities

### New Capabilities
- `mcp-access`: MCP 端点接入能力——挂载 `/mcp`（Streamable HTTP）并复用现有鉴权，作为后续用例/数据集/执行工具的宿主

### Modified Capabilities
<!-- 无 -->

## Impact

- 新增依赖 `mcp`；`requirements.txt`、`requirements.lock`、锁文件体检脚本
- 新增 `app/mcp/` 目录；`app/main.py` 挂载
- 鉴权复用 `app/auth.get_current_user`
- 遵守架构约束：mcp 与 router 同层，只向下依赖 services/crud，不反向依赖
