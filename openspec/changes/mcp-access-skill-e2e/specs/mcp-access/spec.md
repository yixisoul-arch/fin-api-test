## Purpose

提供项目级 skill，说明 AI 如何连接 fin-api-test 的 MCP 端点并正确调用 testcase/dataset/execution 三个工具，并定义端到端主链路的验收标准。

## ADDED Requirements

### Requirement: skill 可加载
系统 SHALL 提供一个项目级 skill（`.workbuddy/skills/` 下），内容包含 MCP 连接配置（URL `/mcp`、鉴权 `X-API-Key`/`Bearer fin_*`）与三个工具（testcase/dataset/execution）的 action 对照表与调用示例。

#### Scenario: skill 被加载
- **WHEN** WorkBuddy 加载该 skill
- **THEN** AI 能据此正确连接 MCP 并调用三个工具

#### Scenario: 鉴权说明完整
- **WHEN** 阅读 skill 内容
- **THEN** 能找到鉴权方式（X-API-Key / Bearer fin_*）与错误排查说明

### Requirement: 端到端主链路
系统 SHALL 支持通过 MCP 工具走通「建数据集 → 建用例 → run → get 结果 → terminate」主链路。

#### Scenario: 完整链路走通
- **WHEN** 依次调用 dataset(create) → testcase(create, 绑定该数据集) → testcase(run) → execution(get) → execution(terminate)
- **THEN** 每步返回符合预期，执行能查到结果、能被终止

#### Scenario: 鉴权失败排查
- **WHEN** 调用任一工具返回鉴权错误
- **THEN** skill 说明能指导排查（凭证缺失/失效）
