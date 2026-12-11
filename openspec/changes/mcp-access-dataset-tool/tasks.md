## 1. 工具实现

- [x] 1.1 新建 `app/mcp/tools/datasets.py`，注册 `dataset` 工具（action 分发，具名字段）；验证：`tools/list` 能列出 `dataset`
- [x] 1.2 实现 list/get/create/update/delete 五个动作，复用现有 crud；验证：增删改查数据集正确

## 2. 测试

- [x] 2.1 新增 `tests/mcp/test_dataset_tool.py`（TDD 先红后绿），覆盖 5 个 action + 校验失败场景；验证：`pytest tests/mcp/test_dataset_tool.py -q` 通过
- [x] 2.2 mypy/ruff 检查；验证：`python -m mypy app`、`python -m ruff check --select F .` 通过
