## Context

地基 change 已提供 `/mcp` 与 `get_mcp_user`。本 change 实现 `dataset` 工具，内部只调用 `app/crud/datasets.py`，不复制逻辑。参见 proposal.md。

## Goals / Non-Goals

**Goals:**
- 单一 `dataset` 工具，action 分发，具名字段
- 内部复用现有 crud

**Non-Goals:**
- 不做 copy、node-config

## Decisions

- **工具粒度**：单一 `dataset` + action 分发（与 testcase 一致，用户要求粗粒度）。
- **字段形态**：具名参数。

## Risks / Trade-offs

- [风险] 数据集字段随服务层演进 → 缓解：工具透传字段，不自行实现校验

## Migration Plan

无数据迁移。
