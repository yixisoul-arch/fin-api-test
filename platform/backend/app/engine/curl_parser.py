"""cURL 命令解析器：将一条或多条 cURL 命令转换为平台可识别的接口预览结构。

复用 HAR 的预览结构（HarPreviewItem），使后续落库链路（previews_to_api_create）完全一致。

支持的 cURL 语法：
    curl -X POST 'http://host/api/order/create' \\
          -H 'Content-Type: application/json' \\
          -H 'Authorization: Bearer xxx' \\
          -d '{"bl_no":"BL001","amount":100}'

    curl 'http://host/api/list?page=1&size=10'

解析策略：
    1. 用 shlex 按 shell 词法拆分，正确处理单/双引号、续行符（\\n）
    2. 提取 URL → path（去掉 protocol://host）
    3. -X / --request 指定方法，缺省按 -d 有无推断 POST/GET
    4. -H / --header 解析请求头（仅用于识别 Content-Type，不导入 header 字段）
    5. -d / --data / --data-raw / --data-binary 解析请求体
       （application/json 解析为结构化字段；x-www-form-urlencoded 按键值对拆解）
    6. query 参数从 URL 解析，有值才导入
    7. 请求体字段全部作为 body 字段导入（带实际值作为默认值）

多条 cURL 命令以空行分隔；也可一行一条。解析失败的命令跳过并记录错误。
"""
import json
import re
import shlex
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from itertools import chain
from typing import Any, cast
from urllib.parse import parse_qs, urlparse

_VALUE_OPTIONS = {
    "-X": "method", "--request": "method",
    "--url": "url",
    "-H": "header", "--header": "header",
    "-d": "data", "--data": "data", "--data-raw": "data", "--data-binary": "data", "--data-ascii": "data",
    "-F": "form", "--form": "form",
}
_SWITCHES = {"--compressed", "-k", "--insecure", "-L", "--location", "-v", "--verbose", "-s", "--silent"}


@dataclass
class _CurlOptions:
    method: str = ""
    url: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    body_text: str = ""
    form_items: list[str] = field(default_factory=list)


def _preprocess_ansi_c_quoting(text: str) -> str:
    """预处理 bash 的 $'...' ANSI-C quoting 语法。

    shlex 不支持 $'...'，会把 $ 当普通字符拼到后面，导致 body 变成 ${...} 无法 json.loads。
    处理方式：把 $'...' 转成普通 '...'（去掉 $ 前缀）。
    内部的 \\u0021 / \\n / \\t 等转义序列原样保留，后续 json.loads 能正确解析。
    """
    return re.sub(r"\$'", "'", text)

def _clean_url(token: str) -> str:
    """剥离 URL 外层成对的反引号（从 markdown/聊天工具复制 cURL 时的常见残留）。"""
    t = token.strip()
    while len(t) >= 2 and t.startswith("`") and t.endswith("`"):
        t = t[1:-1].strip()
    return t


# 非业务 HTTP 方法，跳过
_SKIP_METHODS = {"OPTIONS", "HEAD", "CONNECT", "TRACE"}


def _split_curl_commands(text: str) -> list[str]:
    """把用户粘贴的文本拆分为多条 cURL 命令。

    规则：
    1. 以"curl "开头的行作为新命令起点
    2. 续行符（行尾 \\）连接到下一条
    3. 空行作为命令分隔
    """
    # 统一换行符
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # 把续行符（\ 后跟换行）替换为空格，先合并物理行
    text = re.sub(r"\\\n", " ", text)
    lines = text.split("\n")

    commands: list[str] = []
    current: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            # 空行：结束当前命令
            if current:
                commands.append("\n".join(current))
                current = []
            continue
        # 以 curl 开头（忽略前导空白）且当前已有命令积累 → 新命令起点
        if stripped.lower().startswith("curl ") and current:
            commands.append("\n".join(current))
            current = [stripped]
        elif stripped.lower().startswith("curl "):
            current = [stripped]
        else:
            if current:
                current.append(stripped)
            # 非 curl 开头且无积累 → 忽略（注释/说明文字）
    if current:
        commands.append("\n".join(current))
    return commands


def _looks_like_unknown_option_value(value: str) -> bool:
    # 未知选项可能带参数，普通 URL 和下一个选项不能被吞掉。
    return not value.startswith("-") and not _looks_like_url(value)


def _option_values(tokens: list[str]) -> Iterator[tuple[str, str]]:
    """读出支持的选项及其值，并将裸 URL 视为 URL 选项。"""
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        option = _VALUE_OPTIONS.get(token)
        if option is not None:
            if i < len(tokens):
                yield option, tokens[i]
                i += 1
            continue
        if token in _SWITCHES:
            continue
        if token.startswith("-"):
            if "=" not in token and i < len(tokens) and _looks_like_unknown_option_value(tokens[i]):
                i += 1
            continue
        yield "url", token


def _parse_options(tokens: list[str]) -> _CurlOptions:
    options = _CurlOptions()
    for name, value in _option_values(tokens):
        if name == "method":
            options.method = value.upper()
        elif name == "url" and not options.url:
            candidate = _clean_url(value)
            if _looks_like_url(candidate):
                options.url = candidate
        elif name == "header":
            key, colon, header_value = value.partition(":")
            if colon:
                options.headers[key.strip()] = header_value.strip()
        elif name == "data":
            options.body_text = value
        elif name == "form":
            options.form_items.append(value)
    return options


def _parse_single_curl(cmd: str) -> tuple[dict[str, Any] | None, str | None]:
    """解析单条 cURL 命令为预览项。"""
    try:
        tokens = shlex.split(_preprocess_ansi_c_quoting(cmd), posix=True)
    except ValueError as e:
        return None, f"词法解析失败：{e}"

    if not tokens or tokens[0].lower() != "curl":
        return None, "非 cURL 命令（不以 curl 开头）"

    options = _parse_options(tokens[1:])
    if not options.url:
        return None, "未识别到 URL"

    method = options.method or ("POST" if options.body_text or options.form_items else "GET")
    if method in _SKIP_METHODS:
        return None, f"跳过非业务方法 {method}"

    parsed = urlparse(options.url)
    path = parsed.path or "/"
    if not path.startswith("/"):
        path = "/" + path

    content_type = next(
        (value for key, value in options.headers.items() if key.lower() == "content-type"),
        "",
    )
    body_fields, is_array_body, content_type = _parse_body_fields(options, content_type)
    # 同名字段按 query、正文、表单选项的顺序保留首项。
    fields_by_key: dict[str, dict[str, Any]] = {}
    for item in _urlencoded_fields(parsed.query, location="query"):
        fields_by_key[item["key"]] = item
    for item in body_fields:
        fields_by_key.setdefault(item["key"], item)
    fields = list(fields_by_key.values())

    preview = {
        "method": method,
        "path": path,
        "url": options.url,
        "name": path,
        "field_count": len(fields),
        "fields": fields,
        "is_array_body": is_array_body,
        "content_type": content_type,
    }
    return preview, None


def _looks_like_url(token: str) -> bool:
    """判断 token 是否像 URL（http(s):// 或以 / 开头的路径）"""
    return token.startswith("http://") or token.startswith("https://") or token.startswith("/")


def _unescape_newlines(text: str) -> str:
    """把 $'...' ANSI-C 引号遗留的字面 \\r\\n / \\n 转义还原为真实换行。

    shlex 不解释单引号内的反斜杠，Chrome 复制的 --data-raw multipart 报文里
    \\r\\n 是字面量，需先还原才能按行拆分 part 头与内容。
    """
    return text.replace("\\r\\n", "\r\n").replace("\\n", "\n").replace("\\r", "\r")


def _parse_multipart_body(body_text: str, content_type: str) -> Iterator[dict[str, Any]]:
    """解析 multipart/form-data 请求体（Chrome「Copy as cURL」的 --data-raw 完整报文）。

    文本 part 提取为 string 字段（实际值作默认值）；带 filename 的 part 是文件，
    提取为 file 字段（默认值留空——运行时从文件中心按 file_id 取文件上传）。
    无 body 或解析不出 boundary 时静默跳过，不产生字段。
    """
    if not body_text:
        return
    m = re.search(r'boundary=("?)([^";]+)\1', content_type)
    if not m:
        return
    body = _unescape_newlines(body_text)
    delimiter = "--" + m.group(2)
    for part in body.split(delimiter):
        part = part.lstrip("\r\n")
        if not part or part.startswith("--"):
            continue  # 首个 delimiter 之前的空段与结尾的 "--"
        # part 头与内容以空行分隔
        if "\r\n\r\n" in part:
            head, _, value = part.partition("\r\n\r\n")
        elif "\n\n" in part:
            head, _, value = part.partition("\n\n")
        else:
            continue
        disposition = next(
            (ln for ln in head.replace("\r\n", "\n").split("\n")
             if ln.lower().startswith("content-disposition:")),
            "",
        )
        name_m = re.search(r'name="([^"]*)"', disposition)
        if not name_m:
            continue
        is_file = 'filename="' in disposition
        yield _make_field(
            name_m.group(1), "" if is_file else value.rstrip("\r\n"),
            field_type="file" if is_file else "string",
        )


def _parse_form_items(form_items: list[str]) -> Iterator[dict[str, Any]]:
    for item in form_items:
        name, eq, value = item.partition("=")
        if not eq or not name:
            continue
        if value.startswith("@"):
            # 文件运行时从文件中心选，导入时不记录本地路径。
            yield _make_field(name, "", field_type="file")
        else:
            yield _make_field(name, value)


def _make_field(key: str, default_value: str, *, location: str = "body", field_type: str = "string") -> dict[str, Any]:
    return {
        "key": key,
        "field_type": field_type,
        "default_value": default_value,
        "in": location,
        "required": False,
    }


def _urlencoded_fields(text: str, *, location: str) -> Iterator[dict[str, Any]]:
    for key, values in parse_qs(text, keep_blank_values=True).items():
        yield _make_field(key, values[0], location=location)


def _parse_body_fields(options: _CurlOptions, content_type: str) -> tuple[Iterable[dict[str, Any]], bool, str]:
    body_text = options.body_text
    if not body_text and not options.form_items:
        return (), False, content_type

    normalized = content_type.lower()
    if "multipart" in normalized or options.form_items:
        multipart_fields = _parse_multipart_body(body_text, content_type)
        return chain(multipart_fields, _parse_form_items(options.form_items)), False, content_type or "multipart/form-data"
    if "urlencoded" in normalized:
        return _urlencoded_fields(body_text, location="body"), False, content_type
    if "json" in normalized or not content_type:
        return _parse_json_body(body_text, content_type)
    return (), False, content_type


def _parse_json_body(body_text: str, content_type: str) -> tuple[list[dict[str, Any]], bool, str]:
    try:
        body = json.loads(body_text)
        is_array = isinstance(body, list) and bool(body)
        if is_array:
            body = body[0]
        fields = _extract_body_fields(body) if isinstance(body, dict) else []
        return fields, is_array, content_type or "application/json"
    except ValueError:
        return [], False, content_type or "text/plain"


def _infer_field_type(value: Any) -> str:
    """根据 Python 值推断字段类型"""
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "string"  # 金额等浮点值也用 string，避免精度问题。


def _coerce_default_value(value: Any, field_type: str) -> str:
    """将默认值统一为字符串；array/object 用 JSON 序列化"""
    if value is None:
        return ""
    if field_type in ("array", "object"):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _extract_body_fields(body: dict[str, Any]) -> list[dict[str, Any]]:
    """从请求体 dict 提取顶层字段"""
    fields = []
    for key, value in body.items():
        field_type = _infer_field_type(value)
        default_value = _coerce_default_value(value, field_type)
        fields.append(_make_field(key, default_value, field_type=field_type))
    return fields


def parse_curl_to_previews(text: str) -> tuple[list[dict[str, Any]], list[str]]:
    """解析多条 cURL 命令文本，返回 (预览列表, 错误列表)。

    预览项结构与 HAR 完全一致，可复用 previews_to_api_create 落库。
    同 method+path 去重（保留第一次）。
    """
    commands = _split_curl_commands(text)
    previews: list[dict[str, Any]] = []
    errors: list[str] = []
    seen: set = set()

    for idx, cmd in enumerate(commands, 1):
        if not cmd.strip():
            continue
        preview, err = _parse_single_curl(cmd)
        if err:
            errors.append(f"第 {idx} 条：{err}")
            continue
        if preview is None:
            continue
        dedup_key = (preview["method"], preview["path"])
        if dedup_key in seen:
            errors.append(f"第 {idx} 条：{preview['method']} {preview['path']} 重复，已跳过")
            continue
        seen.add(dedup_key)
        previews.append(preview)

    return previews, errors


def preview_to_fields_for_override(preview: dict[str, Any]) -> list[dict[str, Any]]:
    """供 ApiEdit 覆盖字段场景使用：从单个预览项提取字段列表。

    与 HAR 覆盖字段的前端逻辑保持一致：返回原始字段 dict 列表，
    由前端转换为 ApiField[] 展示对比。
    """
    return cast(list[dict[str, Any]], preview.get("fields", []))


# 复用 har_parser.previews_to_api_create，避免重复落库逻辑
from .har_parser import previews_to_api_create  # noqa: F401
