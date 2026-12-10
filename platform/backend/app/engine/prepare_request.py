"""请求组装 v3：四来源参数模型唯一入口（2026-09-30「动作概念退场」定案）。

节点入参的全部语义收敛到数据集行 params 的取值来源声明，前置动作引擎
（set_field/iterate_set/exec_sql/...）已删除：

1. 骨架：有字段定义 → 空 dict（模板静态值保留）；无字段 → request_template
2. 数组字段建空表占位（嵌套路径参数如 x.0.y 才能落进 list）
3. 参数解析（config.params["body"]）：按 order_params 拓扑序逐个解析
   （constant/func/ref/sql；constant 容器值内嵌 spec 递归求值；SQL 在首个
   引用它的参数之前自然执行）。解析结果注册进注册表（节点.参数路径 +
   末段别名，兼容旧 {{节点.末段}} 引用名）
4. 通配路径参数（列表.*.字段）：容器参数就位后逐元素独立求值写入
   （iterate_set 的声明式等价；同下标同步用 ref 通配表达）
5. 数组元素未配置字段按示例值结构补空串（示例值首元素 = 元素结构契约源，
   2026-10-10 定案「未配置即常量空，请求不缺失字段」，#965/#966 回归）
6. 类型还原（coerce_json_strings）→ 字段类型强转（apply_field_types，
   显式 null 穿透不强转）
7. file 字段剥离 → headers 组装（环境公共头 + 接口模板覆盖 + params.headers
   逐头解析，节点参数压过模板）

引用取值失败 = 节点失败并标明引用链（ReferenceError），不再静默保留占位符。
"""
import json
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from ..services.body_builder import pop_file_fields_from_body
from .nested_path import get_nested_value, set_nested_value
from .param_resolver import resolve_param
from .type_coercer import apply_field_types, coerce_json_strings
from .variables import order_params


@dataclass
class RequestParts:
    """组装产物：JSON body（file 字段已剥离）、最终 headers、multipart file 字段。"""

    body: Any
    headers: dict
    file_fields: list  # [(path, file_id)]


def _empty_placeholder(field_type: str) -> Any:
    """空值占位：string/file/未知 → ""；array → []（PHP 空数组语义）；其余 → None。"""
    if field_type in ("string", "file"):
        return ""
    if field_type == "array":
        return []
    return None


def _register(registry, self_node: str, path: str, value: Any) -> None:
    """参数解析结果入池：完整路径 + 末段别名（旧 {{节点.末段}} 引用名兼容；
    同名末段后写覆盖先写，与旧 set_field 注册语义一致）。"""
    registry.write(self_node, path, value)
    tail = path.rsplit(".", 1)[-1]
    if tail != path:
        registry.write(self_node, tail, value)


def _specialize(spec: Any, idx: int, self_node: str) -> Any:
    """通配下标特化：spec 树内指向本节点的通配引用（var_path 含 *）把 *
    替换为当前元素下标（含 constant 容器内嵌与 func ref 入参）。"""
    if isinstance(spec, list):
        return [_specialize(x, idx, self_node) for x in spec]
    if not isinstance(spec, dict):
        return spec
    out = dict(spec)
    if spec.get("source") == "ref" and spec.get("node_id") == self_node \
            and "*" in (spec.get("var_path") or ""):
        out["var_path"] = spec["var_path"].replace("*", str(idx))
    elif spec.get("source") == "func":
        out["args"] = [
            {**a, "var_path": a["var_path"].replace("*", str(idx))}
            if isinstance(a, dict) and a.get("kind") == "ref"
            and a.get("node_id") == self_node and "*" in (a.get("var_path") or "")
            else a
            for a in (spec.get("args") or [])
        ]
    elif spec.get("source") == "constant":
        out["value"] = _specialize(spec.get("value"), idx, self_node)
    return out


def _apply_wildcard_param(body: Any, path: str, spec: dict, *, registry,
                          self_node: str, db_client) -> None:
    """通配路径参数（列表.*.字段）逐元素展开。

    前缀容器非列表或元素非 dict 时静默跳过（与旧 iterate_set 口径一致）；
    每元素独立求值（func 每次产新值，如逐行 generate_unique_id），
    结果按具体路径（列表.下标.字段）注册。
    """
    prefix = path.split(".*", 1)[0]
    container = get_nested_value(body, prefix)
    if not isinstance(container, list):
        return
    for idx, item in enumerate(container):
        if not isinstance(item, dict):
            continue
        concrete = path.replace("*", str(idx), 1)
        val = resolve_param(concrete, _specialize(spec, idx, self_node),
                            registry=registry, self_node=self_node,
                            db_client=db_client)
        set_nested_value(body, concrete, val)
        registry.write(self_node, concrete, val)


def _example_leaf_paths(example: Any) -> list[str]:
    """array 字段示例值首元素的标量叶子路径（嵌套 dict 递归；list 值整体跳过）。

    示例值首元素在此升格为数组元素的结构契约源：元素中未配置的字段按
    这些叶子路径补空串占位（2026-10-10 定案）。
    """
    if not isinstance(example, dict):
        return []
    out: list[str] = []
    for k, v in example.items():
        if isinstance(v, dict):
            out.extend(f"{k}.{p}" for p in _example_leaf_paths(v))
        elif isinstance(v, list):
            continue
        else:
            out.append(k)
    return out


def _example_first_element(example: Any) -> Any:
    """array 字段示例值（JSON 文本）→ 首元素；非法 JSON / 空数组返回 None"""
    if not example or not isinstance(example, str):
        return None
    try:
        arr = json.loads(example)
    except (json.JSONDecodeError, TypeError):
        return None
    return arr[0] if isinstance(arr, list) and arr else None


def _has_path(obj: Any, path: str) -> bool:
    """路径存在性检查（与 get_nested_value 的区别：值为显式 None 也算存在，
    补空占位不得覆盖显式 null——null 与缺失是两种语义）"""
    cur = obj
    for k in path.split("."):
        if isinstance(cur, dict):
            if k not in cur:
                return False
            cur = cur[k]
        elif isinstance(cur, list) and k.isdigit() and int(k) < len(cur):
            cur = cur[int(k)]
        else:
            return False
    return True


def _request_inputs(api, config) -> tuple[list, dict[str, dict], dict[str, dict]]:
    """Extract the immutable API fields and node parameter sections."""
    fields = getattr(api, "fields", None) or []
    params_cfg = (getattr(config, "params", None) or {}) if config else {}
    return fields, params_cfg.get("body") or {}, params_cfg.get("headers") or {}


def _body_skeleton(api, fields: list) -> tuple[Any, list[str], dict[str, str]]:
    """Create the body skeleton and field type lookup before resolving params."""
    if fields:
        body: Any = {}
        resolve_keys = [f.key for f in fields if f.key]
    else:
        body = deepcopy(api.request_template if api.request_template is not None else {})
        resolve_keys = list(body.keys()) if isinstance(body, dict) else []
    field_types = {f.key: (f.field_type or "string") for f in fields if f.key}

    # Nested index params need their array container before set_nested_value runs.
    for key, ft in field_types.items():
        if ft == "array" and get_nested_value(body, key) in (None, ""):
            set_nested_value(body, key, [])
    return body, resolve_keys, field_types


def _resolve_body_params(body: Any, body_params: dict[str, dict], field_types: dict[str, str],
                         *, registry, self_node: str, db_client) -> None:
    """Resolve configured body params in dependency order and register results."""
    for path in order_params(body_params, self_node):
        spec = body_params[path]
        if "*" in path:
            _apply_wildcard_param(body, path, spec, registry=registry,
                                  self_node=self_node, db_client=db_client)
            continue
        val = resolve_param(path, spec, registry=registry,
                            self_node=self_node, db_client=db_client)
        # Empty scalar values on a top-level array are normalized below.  Skipping
        # registration here also preserves the legacy alias behavior.
        if val in (None, "") and field_types.get(path) == "array":
            continue
        segments = path.split(".")
        # Ignore legacy `scalar.0` paths; deeper nested indexes remain valid.
        if (len(segments) > 1 and segments[1].isdigit()
                and field_types.get(segments[0]) not in (None, "array")):
            continue
        set_nested_value(body, path, val)
        _register(registry, self_node, path, val)


def _fill_unconfigured_fields(body: Any, resolve_keys: list[str], body_params: dict[str, dict],
                              field_types: dict[str, str]) -> None:
    """Fill fields absent from node params while preserving template values."""
    for key in dict.fromkeys(resolve_keys):
        if key in body_params:
            continue
        target = body if not (isinstance(body, list) and body and isinstance(body[0], dict)) else body[0]
        if get_nested_value(target, key) is not None:
            continue
        set_nested_value(target, key, _empty_placeholder(field_types.get(key, "string")))


def _normalize_array_fields(body: Any, field_types: dict[str, str]) -> None:
    """Normalize empty array scalars after configured params have been written."""
    for key, ft in field_types.items():
        if ft == "array" and get_nested_value(body, key) in (None, ""):
            set_nested_value(body, key, [])


def _fill_array_element_defaults(body: Any, fields: list) -> None:
    """Fill missing scalar leaves in array elements from their example contract."""
    for field in fields:
        if not field.key or (field.field_type or "string") != "array":
            continue
        leaves = _example_leaf_paths(_example_first_element(getattr(field, "default_value", None)))
        if not leaves:
            continue
        arr = get_nested_value(body, field.key)
        if not isinstance(arr, list):
            continue
        for item in arr:
            if not isinstance(item, dict):
                continue
            for leaf in leaves:
                if not _has_path(item, leaf):
                    set_nested_value(item, leaf, "")


def _assemble_body(api, fields: list, body_params: dict[str, dict], *, registry,
                   self_node: str, db_client) -> tuple[Any, list]:
    """Build, resolve, coerce, and strip file fields from a request body."""
    body, resolve_keys, field_types = _body_skeleton(api, fields)
    _resolve_body_params(body, body_params, field_types, registry=registry,
                         self_node=self_node, db_client=db_client)
    _fill_unconfigured_fields(body, resolve_keys, body_params, field_types)
    _normalize_array_fields(body, field_types)
    _fill_array_element_defaults(body, fields)

    # 数组请求体（字段骨架路径）：request_template 为 list 表示 body 本身是 [{...}]
    if fields and isinstance(api.request_template, list):
        body = [body]

    # 4. 类型还原与强转
    body = coerce_json_strings(body)
    body = apply_field_types(body, api)

    # 5. file 字段剥离
    return pop_file_fields_from_body(body, api)


def _assemble_headers(api, header_params: dict[str, dict], *, registry,
                      self_node: str, base_headers, db_client) -> dict:
    """Merge base, API template, and node header params in precedence order."""
    headers = {**deepcopy(base_headers or {}),
               **deepcopy(getattr(api, "headers_template", None) or {})}
    headers = {k: v for k, v in headers.items() if v is not None}
    for name, spec in header_params.items():
        headers[name] = resolve_param(f"header:{name}", spec, registry=registry,
                                      self_node=self_node, db_client=db_client)
    return headers


def prepare_request(api, config, *, context, self_node: str,
                    base_headers, db_client) -> RequestParts:
    """Assemble a node request while keeping body and header concerns separate."""
    fields, body_params, header_params = _request_inputs(api, config)
    registry = context.registry
    body, file_fields = _assemble_body(
        api, fields, body_params, registry=registry, self_node=self_node,
        db_client=db_client)
    headers = _assemble_headers(
        api, header_params, registry=registry, self_node=self_node,
        base_headers=base_headers, db_client=db_client)
    return RequestParts(body=body, headers=headers, file_fields=file_fields)
