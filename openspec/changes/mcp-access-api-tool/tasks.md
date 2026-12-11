## 1. 工具实现

- [ ] 1.1 新建 `app/mcp/tools/apis.py`，注册 `api` 工具（action 分发，具名字段，字段不含 crypto_config）；在 `app/mcp/server.py` 导入触发注册；验证：`tools/list` 能列出 `api`
- [ ] 1.2 实现接口本体 list/get/create/update/delete/copy 六个动作，复用 `crud`（legacy.py）；验证：接口增删改查复制正确
- [ ] 1.3 实现分组 list_groups/create_group/update_group/delete_group 四个动作，复用 `crud.*_api_group`；验证：分组增删改查正确

## 2. 测试

- [ ] 2.1 新增 `tests/mcp/test_api_tool.py`（TDD 先红后绿），覆盖 10 个 action + code 冲突 + 删除被引用 + 删除非空分组 + update 仅更新传入字段；验证：`pytest tests/mcp/test_api_tool.py -q` 通过
- [ ] 2.2 mypy/ruff 检查；验证：`python -m mypy app/mcp/tools/apis.py`、`python -m ruff check --select F app/mcp tests/mcp/test_api_tool.py` 通过

## 3. 回归

- [ ] 3.1 运行全量测试确认不回归；验证：`pytest tests -q` 全绿
