## Purpose

提供 MCP 的 `dataset` 工具，让 AI 通过 MCP 对测试数据集进行查询、新建、修改与删除。

## ADDED Requirements

### Requirement: dataset 工具注册
系统 SHALL 在 MCP 服务中注册名为 `dataset` 的工具，通过 `action` 参数分发到 `list`/`get`/`create`/`update`/`delete` 五个动作。

#### Scenario: 工具可列出
- **WHEN** 客户端请求 MCP `tools/list`
- **THEN** 返回结果中包含 `dataset` 工具

### Requirement: 数据集查询
系统 SHALL 支持通过 `list`/`get` action 查询数据集。

#### Scenario: 按 ID 查询
- **WHEN** 客户端调用 `dataset(action="get", dataset_id=存在ID)`
- **THEN** 返回该数据集详情

#### Scenario: 查询不存在的数据集
- **WHEN** 客户端调用 `get` 传入不存在的 dataset_id
- **THEN** 返回明确错误，不含堆栈/SQL

### Requirement: 数据集新建与修改
系统 SHALL 支持通过 `create`/`update` action 新建与修改数据集，字段用具名参数承载。

#### Scenario: 新建数据集
- **WHEN** 客户端调用 `create` 传入合法字段
- **THEN** 数据集落库并返回新数据集

#### Scenario: 字段校验失败
- **WHEN** 客户端传入非法字段
- **THEN** 返回与现有 REST 同口径的校验错误（422 折叠中文一句话）

### Requirement: 数据集删除
系统 SHALL 支持通过 `delete` action 删除数据集。

#### Scenario: 删除数据集
- **WHEN** 客户端调用 `delete` 传入存在的 dataset_id
- **THEN** 数据集被删除并返回成功
