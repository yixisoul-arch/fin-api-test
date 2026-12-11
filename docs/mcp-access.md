# MCP 访问能力使用说明

fin-api-test 平台内嵌 MCP 端点（`/mcp`，Streamable HTTP），让 AI 客户端（Claude / WorkBuddy 等）通过 MCP 操作项目、接口定义与分组、测试用例、数据集，运行用例并查询/终止执行。

MCP 初始化响应也会提供简短的项目、用例、数据集和执行关系提示；详细接入、操作与安全规则以技能文件为准。

> 通用 MCP 操作技能：[`docs/skills/fin-api-test-mcp/SKILL.md`](skills/fin-api-test-mcp/SKILL.md)，包含资源关系、操作流程、数据集配置边界、删除确认和连接步骤。本文暂时保留接入摘要；后续可由该技能作为完整说明源。

## 连接

- 端点：`http://<平台地址>/mcp`（与平台同源，独立于 `/api`）
- 鉴权（二选一）：
  - `X-API-Key: <API 密钥>`
  - `Authorization: Bearer <完整 API 密钥；密钥本身已含 fin_ 前缀>`

## 工具命名与多 MCP 消歧

MCP 客户端会把工具暴露为 `<server_name>__<tool_name>`（双下划线分隔）。本平台 server 名是 `fin-api-test`，因此五个工具的真实全名为：

- `fin-api-test__project`
- `fin-api-test__api`
- `fin-api-test__testcase`
- `fin-api-test__dataset`
- `fin-api-test__execution`

**多 MCP 环境务必用带 `fin-api-test__` 前缀的完整工具名调用，不要用裸名。** `project`、`dataset`、`execution` 是通用名，当一个 agent 同时挂了多个 MCP（如其他数据/测试平台）时极易撞名歧义。不同客户端（Claude Desktop / WorkBuddy / Cursor 等）对前缀的展示规则可能不同，以客户端工具列表里的实际全名为准。下文示例用裸名仅为可读，实际调用请带前缀。

## 五个工具

| 工具 | action | 说明 |
|---|---|---|
| `project` | list / get / create / update / delete | 项目 CRUD（delete 连带清理全部子数据） |
| `api` | list / get / create / update / delete / copy + list_groups / create_group / update_group / delete_group | 接口定义 CRUD + 接口分组 |
| `testcase` | list / get / create / update / delete / run | 用例 CRUD + 运行；按项目列出时也可能包含引用该项目 API 的用例；删除被其它用例 `referenced_case_id` 引用的用例时会拒绝 |
| `dataset` | list / get / create / update / delete | 数据集 CRUD |
| `execution` | get / terminate | 查结果 / 终止执行 |

字段用具名参数承载。`testcase.run` 异步返回 `execution_id`，靠 `execution.get` 查询状态（running/success/failed/terminated）。

## action 字段对照

### project —— 项目

| action | 说明 | 必填字段 | 可选字段 |
|---|---|---|---|
| `list` | 列出项目 | — | — |
| `get` | 查单个项目 | `project_id` | — |
| `create` | 新建项目 | `name` | `description` |
| `update` | 修改项目 | `project_id` | `name`、`description` |
| `delete` | 删除项目（连带清理项目全部子数据） | `project_id` | — |

`delete` 是重操作，被其它项目用例引用时拒绝。

### api —— 接口定义与分组

接口定义本体：

| action | 说明 | 必填字段 | 可选字段 |
|---|---|---|---|
| `list` | 列出接口 | — | `project_id` |
| `get` | 查单个接口 | `api_id` | — |
| `create` | 新建接口 | `project_id`、`name`、`code`、`path` | `group_id`、`category`、`method`（默认 POST）、`description`、`request_template`、`headers_template`、`fields` |
| `update` | 修改接口（未传字段不更新） | `api_id` | 同上可选字段 |
| `delete` | 删除接口（被用例引用时拒绝） | `api_id` | — |
| `copy` | 复制接口（code/name 自动加 `_copy` 后缀） | `api_id` | — |

接口分组：

| action | 说明 | 必填字段 | 可选字段 |
|---|---|---|---|
| `list_groups` | 列出分组 | `project_id` | — |
| `create_group` | 新建分组 | `project_id`、`name` | `parent_id` |
| `update_group` | 修改分组 | `group_id` | `name`、`parent_id` |
| `delete_group` | 删除分组（非空分组拒绝） | `group_id` | — |

`fields` 每个元素字段：`key`（必填）、`label`、`field_type`（默认 string）、`required`、`default_value`、`remark`、`sort_order`。不暴露 `crypto_config`（加密配置由前端维护）。

### testcase —— 用例

| action | 说明 | 必填字段 | 可选字段 |
|---|---|---|---|
| `list` | 列出用例（按项目视角筛选；结果中的 `project_id` 是用例原生归属） | — | `project_id` |
| `get` | 查单个用例 | `case_id` | — |
| `create` | 新建用例 | `project_id`、`name` | `group_id`、`description`、`env_id`、`dag_config`、`node_configs` |
| `update` | 修改用例 | `case_id` | `group_id`、`name`、`description`、`env_id`、`dag_config`、`node_configs` |
| `delete` | 删除用例 | `case_id` | — |
| `run` | 运行用例（异步，返回 execution_id） | `case_id` | `dataset_id` |

`node_configs` 每个元素字段：`node_id`、`api_id`、`referenced_case_id`（与 `api_id` 互斥，引用单节点接口用例）、`post_extract`、`assertions`、`wait_after_ms`、`env_id`。

### dataset —— 数据集

| action | 说明 | 必填字段 | 可选字段 |
|---|---|---|---|
| `list` | 列出数据集 | `project_id` 或 `case_id` | — |
| `get` | 查单个数据集 | `dataset_id` | — |
| `create` | 新建数据集 | `project_id`、`case_id`、`name` | `description` |
| `update` | 修改数据集 | `dataset_id` | `name`、`description` |
| `delete` | 删除数据集 | `dataset_id` | — |

### execution —— 执行

| action | 说明 | 必填字段 |
|---|---|---|
| `get` | 查执行状态/结果 | `exec_id` |
| `terminate` | 终止执行（仅运行中可终止） | `exec_id` |

执行状态枚举：`running`（进行中）/ `success`（成功）/ `failed`（失败）/ `terminated`（已终止）。

## 调用示例

新建项目 → 建接口 → 建用例（引用接口）→ 运行：

```
project(action="create", name="订单系统")

api(action="create", project_id=1, name="创建订单", code="order_create",
    method="POST", path="/order")

testcase(action="create", project_id=1, name="下单用例", env_id=2,
         dag_config={"nodes": [...], "edges": [...]},
         node_configs=[{"node_id": "n1", "api_id": 10}])

run = testcase(action="run", case_id=5)      # 返回 {"execution_id": 123}
result = execution(action="get", exec_id=123) # 返回 {"status": "running", ...}
```

终止执行：
```
execution(action="terminate", exec_id=123)
```

## 鉴权失败排查

- 返回 401「API 密钥无效或已吊销」→ API Key 错误或已吊销，到平台「API 密钥」页重新生成
- 返回 401「未登录或登录已过期」→ 未带凭证，或 JWT 已过期，重新登录获取
- 返回 400「仅运行中的执行可终止」→ 该执行已结束（success/failed/terminated），无需终止

## 注意

- `testcase.run` 是异步的：立即返回 `execution_id`，执行在后台线程池跑，靠 `execution.get` 轮询状态。
- `testcase.create` 会为用例自动建「默认数据集」并绑定，但默认数据集无数据行——执行前需在数据集页完成入参配置（加数据行）。
- 用例绑定多套数据集时，`run` 必须显式指定 `dataset_id`。
- `api.create`/`api.update` 校验 `code` 唯一性；`api.delete` 被用例引用时拒绝。
- `testcase.delete` 在应用层检查用例是否被其他节点通过 `referenced_case_id` 引用；被引用时拒绝删除。该关系保留 ID 并由应用校验，不使用数据库外键。
- `project.delete` 是重操作：连带删除项目全部子数据，被其它项目用例引用时拒绝。
