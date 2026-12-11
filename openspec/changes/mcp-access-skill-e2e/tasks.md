## 1. skill 产出

- [x] 1.1 新建 `.workbuddy/skills/fin-api-test-mcp/SKILL.md`，写连接配置 + 3 工具 action 对照表 + 调用示例 + 鉴权排查；验证：skill 可被 WorkBuddy 加载
- [x] 1.2 在 `docs/` 同步 MCP 使用说明（与 skill 呼应）；验证：文档与 skill 内容一致
- [x] 1.3 工具扩充到 5 个后同步 skill 与 `docs/mcp-access.md`：补 `api`（10 action）与 `project`（5 action）的 action 对照表、调用示例、字段粒度说明（api 不暴露 crypto_config）；验证：文档与 skill 与实现一致（依赖 mcp-access-api-tool、mcp-access-project-tool）

## 2. E2E 验收

- [x] 2.1 新增 `tests/mcp/test_e2e.py`，走通「建数据集 → 建用例 → run → get → terminate」主链路（内存 SQLite + 替身截断后台线程）；验证：`pytest tests/mcp/test_e2e.py -q` 通过
- [x] 2.2 运行全量 MCP 测试确认链路完整；验证：`pytest tests/mcp -q` 全绿
