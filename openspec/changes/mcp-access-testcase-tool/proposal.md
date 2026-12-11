## Why

地基 change（mcp-access-sdk）提供 `/mcp` 端点与鉴权后，需要第一个具体工具让 AI 能操作用例。本 change 实现 `testcase` 工具，覆盖用例的新建/修改/删除/查询/运行全生命周期，并纳入「接口用例复用（引用语义）」。

关联 Issue：#3；批次总览：#1；前置 Change：mcp-access-sdk

## What Changes

- 新增 `app/mcp/tools/testcases.py`，注册 `testcase` 工具
- 6 个 action：`list` / `get` / `create` / `update` / `delete` / `run`
- `create`/`update` 的 node_configs 暴露 `referenced_case_id`（引用单节点原子用例，与 `api_id` 互斥）
- `run` 走执行启动链路：`build_launch_plan`（单数）+ `commit_launch`，返回 execution_id

## Capabilities

### New Capabilities
- `mcp-access/testcase-tool`: 通过 MCP 的 `testcase` 工具对用例进行增删改查与运行

### Modified Capabilities
<!-- 无 -->

## Impact

- 新增 `app/mcp/tools/testcases.py`
- 复用 `app/crud`（用例 CRUD）、`app/services/execution_launcher.py`
- 基线为 fork 最新 `562f4df`，含 `CaseNodeConfig.referenced_case_id`（引用语义）
