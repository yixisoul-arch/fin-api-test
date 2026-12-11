## Why

地基 change 提供 `/mcp` 端点后，AI 需要维护接口（API 定义）及其分组。本 change 实现第 4 个工具 `api`，覆盖接口定义本体 CRUD 与接口分组维护。

关联 Issue：#8；批次总览：#1；前置 Change：mcp-access-sdk

## What Changes

- 新增 `app/mcp/tools/apis.py`，注册 `api` 工具
- 接口定义本体 6 个 action：`list` / `get` / `create` / `update` / `delete` / `copy`
- 接口分组 4 个 action：`list_groups` / `create_group` / `update_group` / `delete_group`

## Capabilities

### New Capabilities
- `mcp-access/api-tool`: 通过 MCP 的 `api` 工具对接口定义与接口分组进行增删改查复制

### Modified Capabilities
<!-- 无 -->

## Impact

- 新增 `app/mcp/tools/apis.py`
- 修改 `app/mcp/server.py`（导入 apis 模块触发注册）
- 复用 `app/crud/legacy.py`（api 与 api_group 的 crud）
- 字段粒度：支持 `name` / `method` / `path` / `code` / `description` / `fields` / `request_template` / `headers_template`；**不暴露** `crypto_config`
- 不做：接口导入（Swagger/HAR/cURL）、单接口调试 debug、契约影响面/同步、契约模板、批量移动、排序、导出
