## Why

后端 3 个 MCP 工具（testcase/dataset/execution）就绪后，缺「AI 如何使用」的接入说明。本 change 产出项目级 skill，并在整条链路完整时承担端到端（E2E）验收。

关联 Issue：#6；批次总览：#1；前置 Change：mcp-access-testcase-tool、mcp-access-dataset-tool、mcp-access-execution-tool

## What Changes

- 新增项目级 skill `.workbuddy/skills/`（如 `fin-api-test-mcp`），含 MCP 连接配置 + 3 工具用法说明与示例
- 承担 E2E 验收：走通「建数据集 → 建用例 → run → get 结果 → terminate」主链路

## Capabilities

### New Capabilities
- `mcp-access/skill`: 项目级 skill，供 AI 理解如何连接并调用 fin-api-test 的 MCP 工具

### Modified Capabilities
<!-- 无 -->

## Impact

- 新增 `.workbuddy/skills/` 目录与 SKILL.md
- 文档：`docs/` 下同步 MCP 使用说明（可选，与 skill 呼应）
- E2E 验收复用 testcase/dataset/execution 三个工具

## E2E 核心用例（承接批次验收）

主链路：建数据集 → 建用例（绑定该数据集）→ run 触发执行 → get 查询结果 → terminate 终止。
前置数据：一个已配置环境的项目；一个可执行的单节点用例。
