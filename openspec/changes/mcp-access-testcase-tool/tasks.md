## 1. 工具实现

- [x] 1.1 新建 `app/mcp/tools/testcases.py`，注册 `testcase` 工具（action 分发，具名字段）；验证：`tools/list` 能列出 `testcase`
- [x] 1.2 实现 list/get 动作，复用现有 crud；验证：查询用例返回与 REST 一致

## 2. 写操作

- [x] 2.1 实现 create/update 动作，字段具名展开，node_configs 透传 `referenced_case_id`；验证：新建/修改用例落库正确
- [x] 2.2 实现 delete 动作；验证：删除用例成功

## 3. 运行

- [x] 3.1 实现 run 动作：`build_launch_plan(db, case, user_id, dataset_ids=dataset_ids)` + `commit_launch([plan], concurrency)`，返回 execution_id；验证：触发后拿到 execution_id，后台线程用替身截断

## 4. 测试

- [x] 4.1 新增 `tests/mcp/test_testcase_tool.py`（TDD 先红后绿），覆盖 6 个 action + 引用语义（referenced_case_id 落库、与 api_id 互斥、非法引用拒绝）；验证：`pytest tests/mcp/test_testcase_tool.py -q` 通过
- [x] 4.2 mypy/ruff 检查；验证：`python -m mypy app`、`python -m ruff check --select F .` 通过
