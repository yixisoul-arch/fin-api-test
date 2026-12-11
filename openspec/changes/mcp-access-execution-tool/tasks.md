## 1. 工具实现

- [x] 1.1 新建 `app/mcp/tools/executions.py`，注册 `execution` 工具（get/terminate）；验证：`tools/list` 能列出 `execution`
- [x] 1.2 实现 get 动作（透传状态，覆盖 running/success/failed/terminated 四态）；验证：查询各状态正确
- [x] 1.3 实现 terminate 动作（复用进程内取消信号）；验证：终止运行中执行成功

## 2. 测试

- [x] 2.1 新增 `tests/mcp/test_execution_tool.py`（TDD 先红后绿），覆盖 get/terminate + 各状态 + 404；terminate 用替身截断后台线程；验证：`pytest tests/mcp/test_execution_tool.py -q` 通过
- [x] 2.2 mypy/ruff 检查；验证：`python -m mypy app`、`python -m ruff check --select F .` 通过
