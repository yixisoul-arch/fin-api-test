## Why

AI 触发用例运行后，需要查询执行结果和终止执行。本 change 实现 `execution` 工具，覆盖 `get`/`terminate` 两个 action，并与 `testcase.run` 返回的 execution_id 语义对齐。

关联 Issue：#5；批次总览：#1；前置 Change：mcp-access-sdk、mcp-access-testcase-tool

## What Changes

- 新增 `app/mcp/tools/executions.py`，注册 `execution` 工具
- 2 个 action：`get`（查状态/结果）、`terminate`（终止执行）
- 状态机 4 态：running / success / failed / terminated

## Capabilities

### New Capabilities
- `mcp-access/execution-tool`: 通过 MCP 的 `execution` 工具查询执行结果与终止执行

### Modified Capabilities
<!-- 无 -->

## Impact

- 新增 `app/mcp/tools/executions.py`
- 复用 `app/crud/executions.py`、`app/crud/legacy.py`（get_execution）
- 基线 = fork 最新 `562f4df`：`build_launch_plan`（单数）+ `commit_launch`，状态机 4 态
