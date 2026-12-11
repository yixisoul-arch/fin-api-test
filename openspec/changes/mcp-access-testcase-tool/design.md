## Context

地基 change 已提供 `/mcp` 与 `get_mcp_user`。本 change 实现 `testcase` 工具。基线上已有：用例 CRUD（`app/crud`）、执行启动（`app/services/execution_launcher.py` 的 `build_launch_plan`/`commit_launch`/`resolve_launch_items`）、节点引用 `CaseNodeConfig.referenced_case_id`。参见 proposal.md。

## Goals / Non-Goals

**Goals:**
- 一个 `testcase` 工具，action 分发，具名字段（不用 JSON 字符串）
- 内部只调用现有 crud/service，不复制业务逻辑
- 纳入 `referenced_case_id` 引用语义

**Non-Goals:**
- 不做 copy/scan-split/split/batch-move/reorder 等边角操作
- 不做批量执行

## Decisions

- **工具粒度**：单一 `testcase` 工具 + action 分发（用户明确要求粗粒度）。备选：细粒度 6 个工具（用户否定，嫌粒度太细）。
- **字段形态**：具名参数（用户选 A）。备选：payload JSON 字符串（AI 填错率高，弃）。
- **run 实现**：复用现有路由同款逻辑——`build_launch_plan(db, case, user_id, dataset_ids=dataset_ids)` + `commit_launch([plan], concurrency)`。
- **引用语义**：node_configs 元素透传 `referenced_case_id`，互斥/单节点/禁自引用等校验由现有保存逻辑承担，工具不重复实现。

## Risks / Trade-offs

- [风险] 粗粒度 action 分发下 AI 可能误传 action → 缓解：工具 description 写明 6 个合法 action 与各自字段
- [风险] `referenced_case_id` 校验规则在服务层演进 → 缓解：工具透传字段、不自行校验，校验随服务层同步

## Migration Plan

无数据迁移。新增工具不改变现有 REST 行为。
