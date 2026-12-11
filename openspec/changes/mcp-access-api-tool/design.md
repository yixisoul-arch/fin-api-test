## Context

地基 change 已提供 `/mcp` 与 `get_mcp_user`。本 change 实现 `api` 工具，内部只调用 `app/crud/legacy.py` 的 api / api_group crud，不复制逻辑。参见 proposal.md。

## Goals / Non-Goals

**Goals:**
- 单一 `api` 工具，action 分发，具名字段
- 接口定义本体 CRUD + copy，接口分组 CRUD
- 内部复用现有 crud

**Non-Goals:**
- 不做接口导入、debug、契约、排序、导出、批量移动
- 不暴露 `crypto_config`

## Decisions

- **工具粒度**：单一 `api` + action 分发（与 testcase/dataset 一致，用户要求粗粒度）。
- **分组处理**：分组 action 用 `list_groups` / `create_group` / `update_group` / `delete_group` 后缀区分，与本体 `list`/`get`/`create`/`update`/`delete` 不撞名。
- **字段形态**：具名参数。
- **update 语义**：仅把用户显式传入的字段放进 `ApiUpdate`（`exclude_unset` 语义），未传字段不更新，避免 method/path 等 NOT NULL 字段被写成 null。
- **code 唯一性**：create 前查 `get_api_by_code`；update 改 code 时同样校验（与 REST 同口径）。
- **删除保护**：`delete` 复用 `crud.delete_api`（被用例引用抛 ValueError）；`delete_group` 复用 `crud.delete_api_group`（非空抛 ValueError），错误信息透传给 AI。

## Risks / Trade-offs

- [风险] 接口字段随服务层演进 → 缓解：工具透传字段，不自行实现校验。
- [风险] `crypto_config` 未暴露 → AI 建接口时无法设置加密，需人工/前端补；属确认的范围取舍。

## Migration Plan

无数据迁移。
