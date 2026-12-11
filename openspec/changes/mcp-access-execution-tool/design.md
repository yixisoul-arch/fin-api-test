## Context

地基 change 提供 `/mcp` 与 `get_mcp_user`；testcase-tool change 的 `run` 返回 execution_id。本 change 实现 `execution` 工具。基线执行机制：`build_launch_plan`（单数）+ `commit_launch`，状态机 4 态（running/success/failed/terminated）。参见 proposal.md。

## Goals / Non-Goals

**Goals:**
- `get` 正确区分 4 态（running/success/failed/terminated）
- `terminate` 复用现有终止逻辑（置 terminated + 同方案连带）

**Non-Goals:**
- 不做 replay/resume/batch-execute

## Decisions

- **工具粒度**：单一 `execution` + action 分发（与 testcase/dataset 一致）。
- **terminate 实现**：复用现有路由同款逻辑（置 terminated + plan_id 连带），不自行实现。
- **get 状态**：直接透传 ExecutionRecord.status 枚举，不额外映射。

## Risks / Trade-offs

- [风险] 状态枚举随上游演进 → 缓解：get 透传状态，不硬编码枚举，随服务层同步

## Migration Plan

无数据迁移。
