## Purpose

提供 MCP 的 `testcase` 工具，让 AI 通过 MCP 对测试用例进行查询、新建、修改、删除与运行。

## ADDED Requirements

### Requirement: testcase 工具注册
系统 SHALL 在 MCP 服务中注册名为 `testcase` 的工具，通过 `action` 参数分发到 `list`/`get`/`create`/`update`/`delete`/`run` 六个动作。

#### Scenario: 工具可列出
- **WHEN** 客户端请求 MCP `tools/list`
- **THEN** 返回结果中包含 `testcase` 工具

#### Scenario: 非法 action 拒绝
- **WHEN** 客户端调用 `testcase` 传入未定义的 action
- **THEN** 返回明确错误，不执行任何副作用

### Requirement: 用例查询
系统 SHALL 支持通过 `testcase` 的 `list`/`get` action 查询用例，返回与现有 REST 一致的数据。

#### Scenario: 按 ID 查询
- **WHEN** 客户端调用 `testcase(action="get", case_id=存在ID)`
- **THEN** 返回该用例详情

#### Scenario: 查询不存在的用例
- **WHEN** 客户端调用 `get` 传入不存在的 case_id
- **THEN** 返回明确错误，不含堆栈/SQL

### Requirement: 用例新建与修改
系统 SHALL 支持通过 `create`/`update` action 新建与修改用例，字段用具名参数承载（project_id/name/description/env_id/dag_config/node_configs 等）。

#### Scenario: 新建用例
- **WHEN** 客户端调用 `create` 传入合法字段
- **THEN** 用例落库并返回新用例

#### Scenario: 引用既有接口用例
- **WHEN** 客户端在 node_configs 某节点传入 `referenced_case_id`（指向单节点原子用例）
- **THEN** 该节点成为引用实例，接口/提取/断言/环境以被引用用例为准

#### Scenario: 引用与接口互斥
- **WHEN** 客户端在同一节点同时传入 `referenced_case_id` 与 `api_id`
- **THEN** 返回校验错误（互斥）

#### Scenario: 非法引用拒绝
- **WHEN** 引用的用例非单节点、或引用自身、或嵌套引用
- **THEN** 返回校验错误（与现有保存校验同口径）

### Requirement: 用例删除
系统 SHALL 支持通过 `delete` action 删除用例。

#### Scenario: 删除用例
- **WHEN** 客户端调用 `delete` 传入存在的 case_id
- **THEN** 用例被删除并返回成功

### Requirement: 用例运行
系统 SHALL 支持通过 `run` action 触发用例执行，返回 execution_id（异步，不阻塞等结果）。

#### Scenario: 触发运行
- **WHEN** 客户端调用 `run` 传入 case_id（可含 dataset_id）
- **THEN** 走 `build_launch_plan` + `commit_launch`，返回 execution_id

#### Scenario: 未绑定数据集
- **WHEN** 用例未绑定数据集且未指定 dataset_id 时调用 `run`
- **THEN** 返回与现有 REST 一致的 400 语义错误

#### Scenario: 多数据集未指定
- **WHEN** 用例绑定多套数据集且未指定 dataset_id 时调用 `run`
- **THEN** 返回 400 语义错误（同现有 REST）
