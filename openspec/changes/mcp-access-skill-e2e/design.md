## Context

三个工具 change 完成后，后端能力齐备。本 change 只做 skill 文档 + E2E 验收，不改后端工具逻辑。参见 proposal.md。

## Goals / Non-Goals

**Goals:**
- 产出可加载的项目级 skill
- 完成 E2E 主链路验收

**Non-Goals:**
- 不改后端工具逻辑

## Decisions

- **skill 位置**：项目级 `.workbuddy/skills/`（用户明确选择），随项目走、团队共享。
- **skill 内容**：连接配置 + 3 工具用法 + 示例（用户选「连接+用法说明」，不含可复用 config 文件）。
- **E2E 归属**：本 change 承担链路完整的端到端验收（批次 #6 约定）。

## Risks / Trade-offs

- [风险] E2E 依赖真实环境/数据集 → 缓解：验收用内存 SQLite + 替身截断后台线程，不依赖外部服务

## Migration Plan

无。
