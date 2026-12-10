"""接口定义解析服务：从 Swagger/OpenAPI/HAR 提取字段、生成接口编码。

从 routers/apis.py 提取，消除路由层过载。被 apis.py 和 har_parser.py 共用。
"""
import json
from collections.abc import Iterable
from typing import Any

from .. import schemas


def path_to_code(path: str, method: str) -> str:
    """路径转接口编码：/api/order/create -> order_create_post

    取最后两段路径拼接，附加 method 后缀。跳过 {param} 形式的路径参数段。
    """
    parts = [p for p in path.strip("/").split("/") if p and not p.startswith("{")]
    if len(parts) >= 2:
        code = "_".join(parts[-2:])
    elif parts:
        code = parts[-1]
    else:
        code = "api"
    return f"{code}_{method.lower()}"


def unique_code(path: str, method: str, taken) -> str:
    """生成不冲突的接口编码：path_to_code 基线，被占用时逐级向前多取一段路径。

    同一系统常有「前缀不同、尾部相同」的接口（/api/Customer/Policy/policyPage
    与 /api/Home/Policy/policyPage 最后两段相同），基线编码相同；占用者是别的
    接口时向前多取一段区分（home_policy_policypage_post），全路径仍冲突则加
    数字后缀。taken：占用判断，set（in 判断）或 callable（code -> bool）。
    """
    if isinstance(taken, (set, frozenset)):
        def _taken(c: str) -> bool:
            return c in taken
    else:
        _taken = taken

    parts = [p for p in path.strip("/").split("/") if p and not p.startswith("{")]
    suffix = f"_{method.lower()}"
    for n in range(2, len(parts) + 1):  # 基线 = 最后两段，与 path_to_code 一致
        cand = "_".join(parts[-n:]) + suffix
        if not _taken(cand):
            return cand
    base = ("_".join(parts) if parts else "api") + suffix
    i = 2
    while _taken(f"{base}_{i}"):
        i += 1
    return f"{base}_{i}"


def resolve_ref(ref: str, spec: dict) -> dict:
    """解析 $ref 引用，支持 #/components/schemas、#/components/parameters、#/definitions"""
    if not ref:
        return {}
    parts = ref.lstrip("#/").split("/")
    cur: Any = spec
    for p in parts:
        if p in ("components", "schemas", "parameters", "definitions"):
            cur = cur.get(p, {}) if isinstance(cur, dict) else {}
            continue
        cur = cur.get(p, {}) if isinstance(cur, dict) else {}
    return cur if isinstance(cur, dict) else {}


def swagger_type_to_field_type(swagger_type: str) -> str:
    """Swagger type 映射到平台 field_type"""
    mapping = {
        "string": "string",
        "integer": "int",
        "number": "string",
        "boolean": "bool",
        "array": "array",
        "object": "object",
    }
    return mapping.get(swagger_type, "string")


def pick_default_value(node: Any) -> Any:
    """从 OpenAPI schema/parameter 节点按优先级提取默认值：
    default > example(单数) > examples(复数,取第一个value) > enum[0] > ""
    覆盖 OpenAPI 3.0 的多种示例写法。
    """
    if not isinstance(node, dict):
        return ""
    val: Any = node.get("default")
    if val is not None:
        return val
    val = node.get("example")
    if val is not None:
        return val
    # OpenAPI 3.0 examples（复数）：{"examples": {"foo": {"value": ...}}}
    examples = node.get("examples")
    if isinstance(examples, dict) and examples:
        first = next(iter(examples.values()))
        if isinstance(first, dict) and "value" in first:
            return first["value"]
        if first is not None:
            return first
    # 枚举类型取第一个值作为示例
    enum_vals = node.get("enum")
    if isinstance(enum_vals, list) and enum_vals:
        return enum_vals[0]
    return ""


def coerce_default(default_value: Any, field_type: str) -> str:
    """将默认值统一为字符串；array/object 用 JSON 序列化"""
    if default_value == "" or default_value is None:
        return ""
    if field_type in ("array", "object") and not isinstance(default_value, str):
        return json.dumps(default_value, ensure_ascii=False)
    return str(default_value)


def _dereference(node: dict, spec: dict) -> dict:
    return resolve_ref(node["$ref"], spec) if "$ref" in node else node


def _parameter_type_and_default(param: dict, spec: dict, is_v3: bool) -> tuple[str, str]:
    # OpenAPI 3 的类型在 schema 中，示例仍以参数顶层为先。
    schema = _dereference(param.get("schema") or {}, spec) if is_v3 else param
    field_type = swagger_type_to_field_type(schema.get("type", "string"))
    default_value = pick_default_value(param)
    if is_v3 and default_value == "":
        default_value = pick_default_value(schema)
    return field_type, coerce_default(default_value, field_type)


def _parameter_fields(
    parameters: Iterable[Any], spec: dict, is_v3: bool,
) -> dict[str, schemas.ApiFieldIn]:
    fields: dict[str, schemas.ApiFieldIn] = {}
    for entry in parameters:
        if not isinstance(entry, dict):
            continue
        param = _dereference(entry, spec)
        loc = param.get("in", "query")
        # 跳过 header 参数（由环境配置/headers_template 管理，不作为业务字段导入）
        if loc == "header":
            continue
        name = param.get("name")
        if not name or name in fields:
            continue
        field_type, default_value = _parameter_type_and_default(param, spec, is_v3)
        if not default_value:
            continue
        description = param.get("description", "") or ""
        fields[name] = schemas.ApiFieldIn(
            key=name,
            label=description or param.get("title", ""),
            field_type=field_type,
            required=bool(param.get("required", False)),
            default_value=default_value,
            remark=f"{loc}参数" + (f"：{description}" if description else ""),
            sort_order=len(fields),
        )
    return fields


def _body_schema_and_example(
    info: dict, parameters: Iterable[Any], is_v3: bool,
) -> tuple[dict | None, Any]:
    if is_v3:
        request_body = info.get("requestBody") or {}
        content = request_body.get("content") or {}
        media = content.get("application/json") or next(iter(content.values()), None)
        if media:
            return media.get("schema"), media.get("example")
    else:  # Swagger 2.0 的请求体是 parameters 中的 body 参数。
        for param in parameters:
            if isinstance(param, dict) and param.get("in") == "body":
                return param.get("schema"), None
    return None, None


def _example_fields(example: Any, *, allow_array: bool = False) -> dict:
    if allow_array and isinstance(example, list) and example:
        example = example[0]
    return example if isinstance(example, dict) else {}


def _body_fields(
    schema: dict, media_example: Any, spec: dict, parameters: dict[str, schemas.ApiFieldIn],
) -> list[schemas.ApiFieldIn]:
    fields: list[schemas.ApiFieldIn] = []
    properties = schema.get("properties") or {}
    required_keys = set(schema.get("required") or [])
    schema_defaults = _example_fields(schema.get("example"))
    media_defaults = _example_fields(media_example, allow_array=True)
    for key, prop in properties.items():
        if key in parameters:
            continue
        prop = _dereference(prop, spec)
        field_type = swagger_type_to_field_type(prop.get("type", "string"))
        default_value = pick_default_value(prop)
        if default_value == "":
            default_value = schema_defaults.get(key, "")
        if default_value == "":
            default_value = media_defaults.get(key, "")
        description = prop.get("description", "")
        fields.append(schemas.ApiFieldIn(
            key=key,
            label=description or prop.get("title") or "",
            field_type=field_type,
            required=key in required_keys,
            default_value=coerce_default(default_value, field_type),
            remark=description,
            sort_order=len(parameters) + len(fields),
        ))
    return fields


def extract_fields_from_spec(
    info: dict, spec: dict, is_v3: bool,
) -> tuple[list[schemas.ApiFieldIn], bool]:
    """提取操作字段，返回 (字段列表, 请求体是否为数组)。

    参数需要有默认值，同名字段优先保留已导入的参数。请求体的所有属性都导入，
    其默认值按属性定义、schema 示例、媒体类型示例的顺序取值。
    """
    parameters = info.get("parameters") or []
    parameter_fields = _parameter_fields(parameters, spec, is_v3)
    schema, media_example = _body_schema_and_example(info, parameters, is_v3)
    if not schema:
        return list(parameter_fields.values()), False
    schema = _dereference(schema, spec)
    is_array_body = schema.get("type") == "array" and "items" in schema
    if is_array_body:
        schema = _dereference(schema["items"], spec)
    body_fields = _body_fields(schema, media_example, spec, parameter_fields)
    return [*parameter_fields.values(), *body_fields], is_array_body
