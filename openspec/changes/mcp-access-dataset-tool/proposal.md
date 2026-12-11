## Why

地基 change 提供 `/mcp` 端点后，AI 需要操作数据集。本 change 实现 `dataset` 工具，覆盖数据集的增删改查。

关联 Issue：#4；批次总览：#1；前置 Change：mcp-access-sdk

## What Changes

- 新增 `app/mcp/tools/datasets.py`，注册 `dataset` 工具
- 5 个 action：`list` / `get` / `create` / `update` / `delete`

## Capabilities

### New Capabilities
- `mcp-access/dataset-tool`: 通过 MCP 的 `dataset` 工具对数据集进行增删改查

### Modified Capabilities
<!-- 无 -->

## Impact

- 新增 `app/mcp/tools/datasets.py`
- 复用 `app/crud/datasets.py`
- 不做数据集复制（copy）、节点配置（node-config）——本次范围外
