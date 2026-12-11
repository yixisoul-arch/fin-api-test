"""api MCP 工具：接口定义的查询、新建、修改、删除、复制，以及接口分组的维护。

粗粒度 + action 分发 + 具名字段。工具内部只调现有 crud，不复制业务逻辑。
字段粒度：name/method/path/code/description/fields/request_template/headers_template；
不暴露 crypto_config（加密配置由前端维护）。
"""
import json
from typing import Any

from app import crud, database, models, schemas
from app.mcp.auth import get_mcp_user
from app.mcp.server import mcp_server


def _to_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def _err(msg: str) -> str:
    return _to_json({"error": msg})


def _serialize_api(api: models.ApiDefinition) -> dict:
    return {
        "id": api.id,
        "project_id": api.project_id,
        "group_id": api.group_id,
        "name": api.name,
        "code": api.code,
        "category": api.category,
        "method": api.method,
        "path": api.path,
        "description": api.description,
        "sort_order": api.sort_order,
        "request_template": api.request_template,
        "headers_template": api.headers_template,
        "fields": [
            {
                "id": f.id,
                "key": f.key,
                "label": f.label,
                "field_type": f.field_type,
                "required": f.required,
                "default_value": f.default_value,
                "remark": f.remark,
                "sort_order": f.sort_order,
            }
            for f in (api.fields or [])
        ],
    }


def _serialize_group(group: models.ApiGroup) -> dict:
    return {
        "id": group.id,
        "project_id": group.project_id,
        "parent_id": group.parent_id,
        "name": group.name,
        "sort_order": group.sort_order,
    }


@mcp_server.tool()
def api(
    action: str,
    api_id: int | None = None,
    project_id: int | None = None,
    group_id: int | None = None,
    parent_id: int | None = None,
    name: str | None = None,
    code: str | None = None,
    category: str | None = None,
    method: str | None = None,
    path: str | None = None,
    description: str | None = None,
    request_template: dict | None = None,
    headers_template: dict | None = None,
    fields: list | None = None,
) -> str:
    """操作接口定义与接口分组。action 取值：

    接口定义：
    - list：列出接口（可选 project_id 过滤）
    - get：按 api_id 查单个接口
    - create：新建接口（需 project_id、name、code、path；可选 group_id、category、
      method（默认 POST）、description、request_template、headers_template、fields）
    - update：修改接口（需 api_id；其余字段按需传，未传不更新）
    - delete：删除接口（需 api_id；被用例引用时拒绝）
    - copy：复制接口（需 api_id；code/name 自动加 _copy 后缀）

    接口分组：
    - list_groups：列出分组（需 project_id）
    - create_group：新建分组（需 project_id、name；可选 parent_id）
    - update_group：修改分组（需 group_id；可选 name、parent_id）
    - delete_group：删除分组（需 group_id；非空分组拒绝）

    fields 每个元素含 key（必填）、label、field_type（默认 string）、required、
    default_value、remark、sort_order。不暴露 crypto_config（加密配置）。
    返回 JSON 字符串。
    """
    db = database.SessionLocal()
    try:
        user = get_mcp_user()

        # ============ 接口定义本体 ============
        if action == "list":
            objs = crud.list_apis(db, project_id, None, None)
            crud.fill_audit_names_batch(db, objs)
            return _to_json([_serialize_api(o) for o in objs])

        if action == "get":
            if api_id is None:
                return _err("get 需要 api_id")
            obj = crud.get_api(db, api_id)
            if not obj:
                return _err(f"接口不存在: {api_id}")
            crud.fill_audit_names(db, obj)
            return _to_json(_serialize_api(obj))

        if action == "create":
            if project_id is None or name is None or code is None or path is None:
                return _err("create 需要 project_id、name、code 和 path")
            if crud.get_api_by_code(db, code):
                return _err(f"接口编码已存在: {code}")
            create_data = schemas.ApiCreate(
                project_id=project_id,
                group_id=group_id,
                name=name,
                code=code,
                category=category,
                method=method or "POST",
                path=path,
                description=description,
                request_template=request_template or {},
                headers_template=headers_template or {},
                fields=fields or [],
            )
            obj = crud.create_api(db, create_data, user.id)
            crud.fill_audit_names(db, obj)
            crud.log_operation(db, user, "create", "api", obj.id, obj.name)
            return _to_json(_serialize_api(obj))

        if action == "update":
            if api_id is None:
                return _err("update 需要 api_id")
            obj = crud.get_api(db, api_id)
            if not obj:
                return _err(f"接口不存在: {api_id}")
            # code 变更时校验唯一性，避免触发数据库 unique 约束的 500 错误
            if code is not None and code != obj.code:
                existing = crud.get_api_by_code(db, code)
                if existing and existing.id != api_id:
                    return _err(f"接口编码已存在: {code}")
            # 只把用户显式传入的字段放进 ApiUpdate（exclude_unset 依赖未传=不更新）
            update_kwargs: dict[str, Any] = {}
            for field_name, value in (
                ("group_id", group_id),
                ("name", name),
                ("code", code),
                ("category", category),
                ("method", method),
                ("path", path),
                ("description", description),
                ("request_template", request_template),
                ("headers_template", headers_template),
                ("fields", fields),
            ):
                if value is not None:
                    update_kwargs[field_name] = value
            update_data = schemas.ApiUpdate(**update_kwargs)
            obj = crud.update_api(db, obj, update_data, user.id)
            crud.fill_audit_names(db, obj)
            crud.log_operation(db, user, "update", "api", obj.id, obj.name)
            return _to_json(_serialize_api(obj))

        if action == "delete":
            if api_id is None:
                return _err("delete 需要 api_id")
            obj = crud.get_api(db, api_id)
            if not obj:
                return _err(f"接口不存在: {api_id}")
            try:
                crud.delete_api(db, obj)
            except ValueError as e:
                return _err(str(e))
            crud.log_operation(db, user, "delete", "api", obj.id, obj.name)
            return _to_json({"message": "已删除", "id": api_id})

        if action == "copy":
            if api_id is None:
                return _err("copy 需要 api_id")
            obj = crud.get_api(db, api_id)
            if not obj:
                return _err(f"接口不存在: {api_id}")
            new_obj = crud.copy_api(db, obj)
            new_obj.created_by = user.id
            new_obj.updated_by = user.id
            db.commit()
            db.refresh(new_obj)
            crud.fill_audit_names(db, new_obj)
            crud.log_operation(db, user, "copy", "api", new_obj.id, new_obj.name)
            return _to_json(_serialize_api(new_obj))

        # ============ 接口分组 ============
        if action == "list_groups":
            if project_id is None:
                return _err("list_groups 需要 project_id")
            groups = crud.list_api_groups(db, project_id)
            return _to_json([_serialize_group(g) for g in groups])

        if action == "create_group":
            if project_id is None or name is None:
                return _err("create_group 需要 project_id 和 name")
            grp_create = schemas.ApiGroupCreate(
                project_id=project_id, name=name, parent_id=parent_id, sort_order=0
            )
            new_grp = crud.create_api_group(db, grp_create)
            crud.log_operation(db, user, "create", "api_group", new_grp.id, new_grp.name)
            return _to_json(_serialize_group(new_grp))

        if action == "update_group":
            if group_id is None:
                return _err("update_group 需要 group_id")
            target_grp = crud.get_api_group(db, group_id)
            if not target_grp:
                return _err(f"接口分组不存在: {group_id}")
            grp_update = schemas.ApiGroupUpdate(name=name, parent_id=parent_id)
            updated_grp = crud.update_api_group(db, target_grp, grp_update)
            crud.log_operation(db, user, "update", "api_group", updated_grp.id, updated_grp.name)
            return _to_json(_serialize_group(updated_grp))

        if action == "delete_group":
            if group_id is None:
                return _err("delete_group 需要 group_id")
            target_grp = crud.get_api_group(db, group_id)
            if not target_grp:
                return _err(f"接口分组不存在: {group_id}")
            try:
                crud.delete_api_group(db, target_grp)
            except ValueError as e:
                return _err(str(e))
            crud.log_operation(db, user, "delete", "api_group", target_grp.id, target_grp.name)
            return _to_json({"message": "已删除", "id": group_id})

        return _err(f"未知 action: {action}")
    finally:
        db.close()
