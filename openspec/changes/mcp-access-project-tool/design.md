## Context

地基 change 已提供 `/mcp` 与 `get_mcp_user`。本 change 实现 `project` 工具，内部只调用 `app/crud/legacy.py` 的 project crud 与 `app/services/deletion_service.py` 的连带删除，不复制逻辑。参见 proposal.md。

## Goals / Non-Goals

**Goals:**
- 单一 `project` 工具，action 分发，具名字段
- 项目 CRUD，内部复用现有 crud / service

**Non-Goals:**
- 不做项目排序（reorder）、项目版本（versions）

## Decisions

- **工具粒度**：单一 `project` + action 分发。
- **字段形态**：具名参数（`name`、`description`）。
- **delete 语义**：复用 `deletion_service.delete_project`（单事务连带清理项目全部子数据 + 跨项目引用保护）；跨项目引用抛 `ResourceInUseError`（AppError 子类，非 ValueError），需单独捕获并转 `{"error": e.message}`。
- **update 语义**：仅把用户显式传入的字段放进 `ProjectUpdate`（未传字段不更新）。

## Risks / Trade-offs

- [风险] `delete` 是重操作（连带删除项目全部子数据）→ 缓解：复用 deletion_service 的引用保护，被引用时整笔拒绝；工具内把错误信息透传给 AI 决策。

## Migration Plan

无数据迁移。
