# MCP 访问能力使用说明

fin-api-test 平台内嵌 MCP 端点（`/mcp`，Streamable HTTP），让 AI 客户端（Claude / WorkBuddy 等）通过 MCP 操作测试用例、数据集，运行用例并查询/终止执行。

> 项目级 skill：`.workbuddy/skills/fin-api-test-mcp/SKILL.md`（内容与本说明一致，供 WorkBuddy 加载）。

## 连接

- 端点：`http://<平台地址>/mcp`（与平台同源，独立于 `/api`）
- 鉴权（二选一）：
  - `X-API-Key: <API 密钥>`
  - `Authorization: Bearer fin_<API 密钥>`

## 三个工具

| 工具 | action | 说明 |
|---|---|---|
| `testcase` | list / get / create / update / delete / run | 用例 CRUD + 运行 |
| `dataset` | list / get / create / update / delete | 数据集 CRUD |
| `execution` | get / terminate | 查结果 / 终止执行 |

字段用具名参数承载。`testcase.run` 异步返回 `execution_id`，靠 `execution.get` 查询状态（running/success/failed/terminated）。

详见 skill 的 action 字段对照表与调用示例。
