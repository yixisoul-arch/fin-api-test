# MCP 访问能力设计文档

> 目标：给 `fin-api-test` 平台增加一个 MCP 接口，让 AI（Claude / WorkBuddy 等）能通过 MCP
> 操作测试平台的用例、数据集，运行用例、查询执行结果、终止执行。

## 1. 需求范围

| 实体 | 能力 | MCP action |
|---|---|---|
| 用例 testcase | 新建、修改、删除、查询、运行 | `list` / `get` / `create` / `update` / `delete` / `run` |
| 数据集 dataset | 新建、修改、删除、查询 | `list` / `get` / `create` / `update` / `delete` |
| 执行 execution | 查询结果、终止执行 | `get` / `terminate` |

**本次明确不做**（留后续迭代）：
- 批量执行（batch-execute）、重放（replay）、续跑（resume）
- 用例复制（copy）、数据集复制、节点配置（node-config）等边角操作

## 2. 技术方案

### 2.1 形态
- FastAPI **内嵌 `/mcp` 端点**（Streamable HTTP 传输），不改造成独立服务。
- 复用现有鉴权 / DB 会话 / service 层，新增代码集中在 `app/mcp/` 目录 + 一处挂载。

### 2.2 鉴权
- 复用现有双通道：`X-API-Key` 头 或 `Authorization: Bearer fin_*`。
- MCP 请求与 REST 请求走同一套鉴权依赖，零新增鉴权逻辑。

### 2.3 工具设计（粗粒度 + action 分发 + 具名字段）
共 **3 个工具**，用 `action` 分发，字段用具名参数（不用 JSON 字符串），AI 填表即可。

```
testcase(
  action: "list" | "get" | "create" | "update" | "delete" | "run"
  # list:   project_id?, group_id?, page?, size?
  # get / delete / run:  case_id
  # create / update:     name, project_id, description?, nodes?, ...（用例字段具名展开）
  # run:   case_id, dataset_id?
)

dataset(
  action: "list" | "get" | "create" | "update" | "delete"
  # 同理，dataset 字段具名展开
)

execution(
  action: "get" | "terminate"
  # get / terminate:  exec_id
)
```

### 2.4 运行形态（异步）
- `testcase.run` 触发执行后**立即返回 `execution_id`**（后台线程池异步执行），
  与现有 REST `POST /testcases/{id}/execute` 语义一致。
- 结果靠 `execution.get` 按 `exec_id` 查询状态/结果（对应现有 `GET /executions/{id}`）。
- 不改成「阻塞等结果」——那会让 MCP 调用长时间挂起。

## 3. 与现有代码的映射

| MCP 工具 action | 现有 REST 端点 / 服务 |
|---|---|
| `testcase.list` | `GET /testcases` |
| `testcase.get` | `GET /testcases/{case_id}` |
| `testcase.create` | `POST /testcases` |
| `testcase.update` | `PUT /testcases/{case_id}` |
| `testcase.delete` | `DELETE /testcases/{case_id}` |
| `testcase.run` | `POST /testcases/{case_id}/execute`（`build_launch_plan` + `commit_launch`） |
| `dataset.*` | `GET/POST/PUT/DELETE /datasets` |
| `execution.get` | `GET /executions/{exec_id}` |
| `execution.terminate` | `POST /executions/{exec_id}/terminate` |

工具内部直接调用现有 `crud` / `services`，**不复制业务逻辑**。

## 4. 交付物

1. **后端 MCP 能力**：`app/mcp/` 目录（server、鉴权依赖、3 个工具）+ `app/main.py` 挂载 `/mcp`。
2. **项目级 skill**：`.workbuddy/skills/` 下的接入 skill，内容为 MCP 连接配置 + 3 个工具用法说明与示例，供 AI 理解如何调用。

## 5. 开发方式

- TDD：先写失败测试（RED）→ 最少实现（GREEN）→ 重构。
- 新 feature 分支 `feat/mcp-access`，完成后给出 合并 / 开 PR / 保留 / 丢弃 选项。
- 遵守仓库约定：路由不写库、依赖方向 `routers → services → crud → models`、测试放 `tests/`。

## 6. 技术选型

- MCP Python SDK：`mcp>=1.8.0`（官方 Streamable HTTP 支持起点），项目 Python 3.12 兼容。
- 传输：Streamable HTTP（比 SSE 并发高、更稳、易部署）。
