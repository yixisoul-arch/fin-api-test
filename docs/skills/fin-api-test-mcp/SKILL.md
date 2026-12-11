---
name: fin-api-test-mcp
description: 当 Agent 需要连接 fin-api-test 远程 MCP 服务并操作项目、接口、测试用例、数据集或执行记录时使用。
---

# fin-api-test MCP 操作指南

本技能用于指导 Agent 通过 `fin-api-test` MCP 服务操作平台资源，说明资源间的关系、跨工具传递的 ID 和常见操作流程。使用本技能不代表用户已授权执行当前请求之外的变更。

## 安装技能并连接 MCP

### 安装本技能

本文件所在目录 `docs/skills/fin-api-test-mcp/` 是技能的项目源文件。把整个 `fin-api-test-mcp` 目录复制或安装到目标 Agent 客户端支持的 skills 目录，并确保客户端能发现其中的 `SKILL.md`。各客户端的技能发现目录和安装方式不同，请使用对应客户端的说明；不要只复制 MCP 配置而漏装本技能。项目更新本技能后，重新同步该目录到客户端。

### 配置 MCP 服务

在目标 Agent 客户端添加一个远程 MCP 服务，配置值如下：

| 配置项 | 值 |
|---|---|
| 服务名称 | `fin-api-test` |
| 传输方式 | Streamable HTTP |
| 服务地址 | `http(s)://<平台域名>/mcp` |
| 鉴权方式 | 选择下列任一种请求头 |

平台地址与 Web 页面同源，MCP 路径是 `/mcp`，不需要添加 `/api`。服务通过现有 API Key 鉴权，可任选一种请求头：

```text
X-API-Key: <平台 API 密钥>
```

或：

```text
Authorization: Bearer <完整的平台 API 密钥，密钥本身已含 fin_ 前缀>
```

API 密钥由平台的「API 密钥」页面创建或管理。将密钥配置在 MCP 客户端的安全凭据或环境变量中；不要写进本技能文件，也不要把真实密钥发送给 Agent 之外的人。

不同客户端的配置界面或配置文件格式可能不同，但都需要设置上述服务地址和一个鉴权请求头。配置前确认客户端支持 Streamable HTTP 和自定义请求头。连接后，在客户端的 MCP 工具清单中确认能看到 `project`、`api`、`testcase`、`dataset` 和 `execution` 五类工具。

### 确认连接并选择正确工具

使用实际客户端执行 `project(action="list")`，确认服务已连通且返回当前凭据可访问的项目。若返回 401：

- `API 密钥无效或已吊销`：检查密钥是否粘贴完整、是否使用 `fin_` 前缀格式，以及密钥是否仍有效；必要时在平台重新生成。
- `未登录或登录已过期`：客户端没有发送有效凭据，检查 MCP 请求头配置。

MCP 客户端可能把工具显示为 `<server_name>__<tool_name>`。多服务环境下应选 `fin-api-test` 对应的工具；若显示完整名称，使用 `fin-api-test__project`、`fin-api-test__api`、`fin-api-test__testcase`、`fin-api-test__dataset` 或 `fin-api-test__execution`。以客户端实际展示的名称为准。

本技能可单独分发和使用，不依赖仓库内其他接入文档。调用工具时仍应以 MCP 客户端返回的工具描述和参数定义为准。

## 资源关系

```text
Project（project_id）
├── API（api_id），可归入 API 分组（group_id）
├── Test Case（case_id），每个用例有原生 project_id
│   ├── 画布节点通过 api_id 引用 API，或通过 referenced_case_id 引用单节点接口用例
│   ├── Dataset（dataset_id）通过 case_id 归属于用例
│   └── Execution（execution_id / exec_id）记录用例运行
└── 其他项目资源，例如环境和定时任务
```

- 一个 API 归属于一个项目。测试用例也有原生 `project_id`；如果用例引用了另一个项目的 API，它可能同时出现在两个项目的查询结果中。用例结果里的 `project_id` 仍表示用例的原生归属项目。应检查节点的 `api_id` 或 `referenced_case_id` 来识别依赖关系。
- 单个节点配置中的 `api_id` 与 `referenced_case_id` 互斥。被引用的用例必须是单节点接口用例，不支持嵌套引用。
- 一个数据集归属于一个用例，应通过 `case_id` 判断其所属用例。结果也会返回 `project_id`，但运行时会校验数据集的 `case_id` 是否等于目标用例。
- 数据集的 `bound` 表示它是否属于用例的默认运行选择范围。`testcase.run(dataset_id=...)` 可以为本次运行临时指定一个数据集，不会更改 `bound`。
- 执行记录关联 `case_id`，并记录本次使用的 `dataset_id`。`testcase.run` 返回执行记录 ID，字段名是 `execution_id`；调用 `execution.get` 时要把该值作为 `exec_id` 传入。

请区分以下 ID：

| 资源 | 结果中的 ID | 查询时使用的参数 |
|---|---|---|
| 项目 Project | `id` | `project_id` |
| 接口 API | `id` | `api_id` |
| 测试用例 Test Case | `id` | `case_id` |
| 数据集 Dataset | `id` | `dataset_id` |
| 执行记录 Execution | `id`；运行时返回为 `execution_id` | `exec_id` |
| API 分组 | `id` | `group_id` |

## 操作流程

### 1. 先发现并检查资源

1. 调用 `project(action="list")` 查找项目，并使用返回的 `id`。需要核对项目名称或描述时，调用 `project(action="get", project_id=...)`。
2. 调用 `api(action="list", project_id=...)` 查看项目中的接口。修改或删除接口前，先调用 `api(action="get", api_id=...)` 核对目标。
3. 调用 `testcase(action="list", project_id=...)` 查看该项目视角下可见的用例。结果可能包含原生归属其他项目、但引用了当前项目 API 的用例。检查返回的 `project_id` 和 `node_configs`，区分原生归属与依赖关系。调用 `testcase(action="get", case_id=...)` 查看单个用例。
4. 调用 `dataset(action="list", case_id=...)` 查看某个用例的全部数据集及其 `bound` 状态。选择运行数据集时，优先使用按 `case_id` 查询的结果。

MCP 不支持按 API 引用关系搜索用例、不提供项目历史归属，也不支持把用例移动到其他项目。除非其他来源能证明历史信息，否则不要声称用例过去属于另一个项目。需要广泛搜索时，可以不传 `project_id` 调用 `testcase(action="list")`，再检查返回的节点引用；不能把带项目过滤条件的结果当作用例原生归属清单。

### 2. 创建或修改项目资源

- 新建项目：`project(action="create", name=..., description=...)`。
- 新建接口：`api(action="create", project_id=..., name=..., code=..., path=...)`。需要时再设置 `method`、`description`、请求或响应模板、字段和 `group_id`。`code` 必须唯一。
- 新建用例：`testcase(action="create", project_id=..., name=..., ...)`。`dag_config` 描述画布节点和连线；每个 `node_configs` 元素通过 `node_id` 关联节点，并设置 `api_id` 或 `referenced_case_id`，也可以包含 `post_extract`、`assertions`、`wait_after_ms` 和 `env_id`。
- `node_configs` 中的 `node_id` 必须与画布节点的 `id` 相同。例如，创建一个调用 API 的单节点用例：

  ```text
  dag_config={"nodes":[{"id":"n1","position":{"x":0,"y":0},"data":{"label":"创建订单"}}],"edges":[]}
  node_configs=[{"node_id":"n1","api_id":<API_ID>}]
  ```

  多步骤流程应通过画布节点 ID 配置 `edges`。
- 修改资源前先读取目标并记下 ID。调用 `project.update`、`api.update` 或 `testcase.update` 时，只传递确实要修改的字段。用例的 `node_configs` 是编排结构配置，不能用它编辑数据集中的请求数据。
- API 分组通过 `api(action="list_groups" | "create_group" | "update_group" | "delete_group", ...)` 管理。

如果用例节点引用了其他项目的 API，该节点应使用 API 所属项目的环境。MCP 会校验节点环境与所引用 API 的项目是否一致。

### 3. 需要时到平台页面配置数据集

创建用例时，平台会自动创建并绑定一个默认数据集。调用 `dataset(action="create", project_id=..., case_id=..., name=...)` 可以新建其他数据集，但新数据集不会自动绑定，也不会填入请求数据。

MCP 工具不支持编辑数据集的数据行或节点请求数据，也不支持修改用例的数据集绑定。需要填写请求参数或调整默认绑定时，请让用户到 fin-api-test 页面操作。不要把 `testcase.update(node_configs=...)` 当作编辑数据集请求值的方式。

数据集工具支持 `list`、`get`、`create`、`update`（仅名称和描述）和 `delete`，不支持读写数据行。数据集必须有数据行才能运行。

### 4. 运行用例并检查结果

运行前，确认用例已配置有效的执行环境，数据集也已配置数据行。调用顺序如下：

```text
testcase(action="run", case_id=<用例ID>)
  -> {"execution_id": <执行记录ID>}
execution(action="get", exec_id=<执行记录ID>)
  -> {"status": "running" | "success" | "failed" | "terminated", ...}
```

- 未指定 `dataset_id` 时，运行用例当前绑定的数据集。绑定集必须恰好有一个；没有绑定集或绑定了多个数据集时，工具会返回错误。
- 指定 `dataset_id` 时，数据集必须存在、属于该用例且至少有一行数据。它可以处于未绑定状态；指定它只影响本次运行，不更改用例绑定。
- 每次运行使用所选数据集的第一行。MCP 不支持选择其他行或编辑数据行。
- 运行是异步的。将返回的 `execution_id` 作为 `exec_id` 传给 `execution(action="get")`，直到状态进入终态。依据返回的状态和摘要报告结果；工具受理运行不代表运行成功。
- `execution(action="terminate", exec_id=...)` 可能连带终止同一执行方案中其他仍在运行的记录。用户要求停止执行时，应考虑这一影响；如果其他方案成员可能受影响，应向用户说明范围。

### 5. 删除前先说明影响并取得确认

调用任何 `delete` action 前，先通过 ID 和名称核实目标，检查 MCP 能查询到的关系，并告诉用户将删除什么、已知依赖或阻塞，以及哪些影响无法完整预览。得到用户明确确认后才能调用删除工具。用户只说“删除”不等于已确认删除影响范围。

已知行为：

| 删除操作 | 已知影响或限制 |
|---|---|
| `project(action="delete", project_id=...)` | 删除项目拥有的环境、API 和用例分组、API 及其字段、用例及执行历史、数据集及数据行、定时任务、执行方案及成员、API Key、字段字典、文件分类和文件记录、接口契约模板及版本。只有其他项目没有引用的物理文件才会删除。跨项目用例引用了该项目的 API、环境、契约模板或接口用例时，整次删除会被拒绝。 |
| `api(action="delete", api_id=...)` | 有用例节点引用此 API 时会被拒绝。删除 API 时也会删除其字段和未被节点绑定的接口契约模板。 |
| `api(action="delete_group", group_id=...)` | 仅空分组可以删除；仍有子分组或接口的分组会被拒绝。 |
| `testcase(action="delete", case_id=...)` | 删除用例、其私有数据集及数据行、定时任务、执行历史和方案成员引用。MCP 和 REST 都会在应用层检查入站 `referenced_case_id`，被其他用例引用时拒绝删除；数据库列不使用外键。MCP 删除定时任务记录后，也不会同步移除内存中的调度任务。 |
| `dataset(action="delete", dataset_id=...)` | 删除数据集及其数据行。已绑定的数据集会被拒绝删除；请让用户先在页面取消绑定。 |

MCP 没有删除影响预览。工具不提供全部定时任务、执行历史、契约模板绑定或完整入站引用清单。列出全部用例并检查节点配置能发现一部分入站引用，但不能作为完整影响报告。不要声称已经穷尽检查影响。如果重要依赖无法通过现有工具检查，说明这一限制，并请用户先在页面检查目标，再确认删除。如果服务端因资源仍被引用或绑定而拒绝删除，报告返回的阻塞信息并停止；不要尝试绕过限制。

## 工具速查

MCP 共提供五类工具。每个工具的结果以 JSON 文本返回；应检查是否包含 `error`，确认操作成功后再继续。

| 工具 | 支持的 action |
|---|---|
| `project` | `list`、`get`、`create`、`update`、`delete` |
| `api` | `list`、`get`、`create`、`update`、`delete`、`copy`、`list_groups`、`create_group`、`update_group`、`delete_group` |
| `testcase` | `list`、`get`、`create`、`update`、`delete`、`run` |
| `dataset` | `list`、`get`、`create`、`update`、`delete` |
| `execution` | `get`、`terminate` |

各 action 的必填参数与其他支持参数：

| action | 必填参数 | 其他支持参数 |
|---|---|---|
| `project.get`、`project.update`、`project.delete` | `project_id` | `project.update`：`name`、`description` |
| `project.create` | `name` | `description` |
| `api.list` | 无 | `project_id` |
| `api.get`、`api.delete`、`api.copy` | `api_id` | 无 |
| `api.create` | `project_id`、`name`、`code`、`path` | `group_id`、`category`、`method`（默认 `POST`）、`description`、`request_template`、`headers_template`、`fields` |
| `api.update` | `api_id` | `api.create` 的接口字段；未传字段不会更新 |
| `api.list_groups` | `project_id` | 无 |
| `api.create_group` | `project_id`、`name` | `parent_id` |
| `api.update_group`、`api.delete_group` | `group_id` | `api.update_group`：`name`、`parent_id` |
| `testcase.list` | 无 | `project_id`（按项目可见性过滤；当前 MCP 实现不支持 `group_id`） |
| `testcase.get`、`testcase.delete`、`testcase.run` | `case_id` | `testcase.run`：`dataset_id` |
| `testcase.create` | `project_id`、`name` | `group_id`、`description`、`env_id`、`dag_config`、`node_configs` |
| `testcase.update` | `case_id` | `group_id`、`name`、`description`、`env_id`、`dag_config`、`node_configs` |
| `dataset.list` | `project_id` 或 `case_id` | 无 |
| `dataset.get`、`dataset.update`、`dataset.delete` | `dataset_id` | `dataset.update`：`name`、`description` |
| `dataset.create` | `project_id`、`case_id`、`name` | `description` |
| `execution.get`、`execution.terminate` | `exec_id` | 无 |

`api.create` 和 `api.update` 的 `fields` 中，每个元素支持 `key`（必填）、`label`、`field_type`、`required`、`default_value`、`remark` 和 `sort_order`。MCP 不提供 API 的 `crypto_config`。

## 常见错误及处理方式

- 用例没有绑定数据集，或绑定了多个数据集：请用户到页面选择默认绑定；如果只想临时运行一套数据，可以传入一个 `dataset_id`。
- 数据集没有数据行或请求数据：请用户到页面配置数据集。
- 数据集不属于目标用例：改用 `dataset(action="list", case_id=<目标用例ID>)` 返回的数据集。
- 用例没有有效执行环境：请用户到页面配置用例或节点环境。
- 删除因资源被引用或绑定而失败：报告阻塞信息，并让用户到页面处理；不要擅自删除其他资源来强行完成操作。
