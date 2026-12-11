## 1. 工具实现

- [x] 1.1 新建 `app/mcp/tools/projects.py`，注册 `project` 工具（action 分发，具名字段）；在 `app/mcp/server.py` 导入触发注册；验证：`tools/list` 能列出 `project`
- [x] 1.2 实现 list/get/create/update/delete 五个动作，复用 `crud`（legacy.py）+ `deletion_service.delete_project`；验证：项目增删改查正确，删除走连带清理

## 2. 测试

- [x] 2.1 新增 `tests/mcp/test_project_tool.py`（TDD 先红后绿），覆盖 5 个 action + 删除被跨项目引用（ResourceInUseError）+ update 仅更新传入字段；验证：`pytest tests/mcp/test_project_tool.py -q` 通过
- [x] 2.2 mypy/ruff 检查；验证：`python -m mypy app/mcp/tools/projects.py`、`python -m ruff check --select F app/mcp tests/mcp/test_project_tool.py` 通过

## 3. 回归

- [x] 3.1 运行全量测试确认不回归；验证：`pytest tests -q` 全绿
