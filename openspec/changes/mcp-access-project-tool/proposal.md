## Why

接口（API）挂在项目（project）之下。项目是顶层容器，AI 需要能通过 MCP 维护项目本身，才能形成「建项目 → 建接口 → 建用例」的完整闭环。本 change 实现第 5 个工具 `project`，覆盖项目 CRUD。

关联 Issue：#9；批次总览：#1；前置 Change：mcp-access-sdk

## What Changes

- 新增 `app/mcp/tools/projects.py`，注册 `project` 工具
- 5 个 action：`list` / `get` / `create` / `update` / `delete`

## Capabilities

### New Capabilities
- `mcp-access/project-tool`: 通过 MCP 的 `project` 工具对项目进行增删改查

### Modified Capabilities
<!-- 无 -->

## Impact

- 新增 `app/mcp/tools/projects.py`
- 修改 `app/mcp/server.py`（导入 projects 模块触发注册）
- 复用 `app/crud/legacy.py`（project crud）、`app/services/deletion_service.py`（连带删除）
- 字段粒度：`name`、`description`（项目本体仅这两个字段）
- 不做：项目排序（reorder）、项目版本（versions）
