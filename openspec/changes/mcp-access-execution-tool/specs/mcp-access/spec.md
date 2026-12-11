## Purpose

提供 MCP 的 `execution` 工具，让 AI 通过 MCP 查询执行状态/结果并终止执行。

## ADDED Requirements

### Requirement: execution 工具注册
系统 SHALL 在 MCP 服务中注册名为 `execution` 的工具，通过 `action` 参数分发到 `get`/`terminate` 两个动作。

#### Scenario: 工具可列出
- **WHEN** 客户端请求 MCP `tools/list`
- **THEN** 返回结果中包含 `execution` 工具

### Requirement: 查询执行结果
系统 SHALL 支持通过 `get` action 按 execution_id 查询执行状态与结果，状态覆盖 running/success/failed/terminated 四态。

#### Scenario: 查询执行中
- **WHEN** 客户端调用 `get` 传入处于 running 状态的 execution_id
- **THEN** 明确返回「执行中」，不误判为失败

#### Scenario: 查询已结束
- **WHEN** 客户端调用 `get` 传入已结束（success/failed/terminated）的 execution_id
- **THEN** 返回最终状态与步骤/断言结果

#### Scenario: 查询不存在
- **WHEN** 客户端调用 `get` 传入不存在的 execution_id
- **THEN** 返回 404 语义错误

### Requirement: 终止执行
系统 SHALL 支持通过 `terminate` action 终止执行，置为 terminated 状态，并连带终止同方案的 running 记录。

#### Scenario: 终止运行中执行
- **WHEN** 客户端调用 `terminate` 传入 running 状态的 execution_id
- **THEN** 执行被终止，状态转为 terminated，返回结果

#### Scenario: 终止非运行中执行
- **WHEN** 客户端调用 `terminate` 传入非 running 状态的 execution_id
- **THEN** 返回「仅运行中的执行可终止」语义错误（400，与现有 REST 一致）
