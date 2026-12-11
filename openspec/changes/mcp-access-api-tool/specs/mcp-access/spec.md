## Purpose

提供 MCP 的 `api` 工具，让 AI 通过 MCP 对接口定义（ApiDefinition）进行查询、新建、修改、删除、复制，并维护接口分组（ApiGroup）。

## ADDED Requirements

### Requirement: api 工具注册
系统 SHALL 在 MCP 服务中注册名为 `api` 的工具，通过 `action` 参数分发到接口定义本体的 `list`/`get`/`create`/`update`/`delete`/`copy` 与接口分组的 `list_groups`/`create_group`/`update_group`/`delete_group`。

#### Scenario: 工具可列出
- **WHEN** 客户端请求 MCP `tools/list`
- **THEN** 返回结果中包含 `api` 工具

### Requirement: 接口查询
系统 SHALL 支持通过 `list`/`get` action 查询接口定义。

#### Scenario: 按 ID 查询
- **WHEN** 客户端调用 `api(action="get", api_id=存在ID)`
- **THEN** 返回该接口详情（含 fields、request_template、headers_template）

#### Scenario: 查询不存在的接口
- **WHEN** 客户端调用 `get` 传入不存在的 api_id
- **THEN** 返回明确错误，不含堆栈/SQL

### Requirement: 接口新建与修改
系统 SHALL 支持通过 `create`/`update` action 新建与修改接口，字段用具名参数承载（`name`/`method`/`path`/`code`/`description`/`fields`/`request_template`/`headers_template`）。

#### Scenario: 新建接口
- **WHEN** 客户端调用 `create` 传入合法字段（project_id、name、code、path）
- **THEN** 接口落库并返回新接口

#### Scenario: 接口编码冲突
- **WHEN** 客户端调用 `create`/`update` 传入已存在的 code
- **THEN** 返回明确错误「接口编码已存在」，不触发数据库 500

#### Scenario: 修改仅更新传入字段
- **WHEN** 客户端调用 `update` 只传 name
- **THEN** 仅 name 更新，method/path 等未传字段保持原值

### Requirement: 接口删除与复制
系统 SHALL 支持通过 `delete`/`copy` action 删除与复制接口。

#### Scenario: 删除被引用的接口
- **WHEN** 客户端调用 `delete` 删除被用例节点引用的接口
- **THEN** 返回明确错误并提示引用用例名，接口不被删除

#### Scenario: 复制接口
- **WHEN** 客户端调用 `copy` 传入存在的 api_id
- **THEN** 返回副本（name/code 自动加 `_copy` 后缀）

### Requirement: 接口分组维护
系统 SHALL 支持通过 `list_groups`/`create_group`/`update_group`/`delete_group` action 维护接口分组。

#### Scenario: 删除非空分组
- **WHEN** 客户端调用 `delete_group` 删除仍有接口或子分组的分组
- **THEN** 返回明确错误，分组不被删除
