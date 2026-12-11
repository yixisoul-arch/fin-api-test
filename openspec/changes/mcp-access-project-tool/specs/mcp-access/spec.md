## Purpose

提供 MCP 的 `project` 工具，让 AI 通过 MCP 对项目（Project）进行查询、新建、修改、删除。

## ADDED Requirements

### Requirement: project 工具注册
系统 SHALL 在 MCP 服务中注册名为 `project` 的工具，通过 `action` 参数分发到 `list`/`get`/`create`/`update`/`delete` 五个动作。

#### Scenario: 工具可列出
- **WHEN** 客户端请求 MCP `tools/list`
- **THEN** 返回结果中包含 `project` 工具

### Requirement: 项目查询
系统 SHALL 支持通过 `list`/`get` action 查询项目。

#### Scenario: 按 ID 查询
- **WHEN** 客户端调用 `project(action="get", project_id=存在ID)`
- **THEN** 返回该项目详情

#### Scenario: 查询不存在的项目
- **WHEN** 客户端调用 `get` 传入不存在的 project_id
- **THEN** 返回明确错误，不含堆栈/SQL

### Requirement: 项目新建与修改
系统 SHALL 支持通过 `create`/`update` action 新建与修改项目，字段用具名参数承载（`name`/`description`）。

#### Scenario: 新建项目
- **WHEN** 客户端调用 `create` 传入 name
- **THEN** 项目落库并返回新项目

#### Scenario: 修改仅更新传入字段
- **WHEN** 客户端调用 `update` 只传 name
- **THEN** 仅 name 更新，description 保持原值

### Requirement: 项目删除
系统 SHALL 支持通过 `delete` action 删除项目，复用 `deletion_service.delete_project`（连带清理项目全部子数据）。

#### Scenario: 删除被跨项目引用的项目
- **WHEN** 客户端调用 `delete` 删除被其它项目用例节点引用的项目
- **THEN** 返回明确错误并提示引用方，项目不被删除（`ResourceInUseError` 转 error）

#### Scenario: 删除项目
- **WHEN** 客户端调用 `delete` 传入存在且未被引用的 project_id
- **THEN** 项目及其子数据被删除并返回成功
