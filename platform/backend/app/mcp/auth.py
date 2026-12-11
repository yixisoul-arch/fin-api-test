"""MCP 请求鉴权：复用现有 X-API-Key / Bearer fin_* 双通道，把解析出的 user 放进 contextvar。

MCP 工具不是 FastAPI 端点，拿不到 Depends(get_current_user)。这里的做法是：
- main.py 在 /mcp 挂载前用一个中间件，从请求头提取凭证，复用 app.auth 的
  resolve_api_key_user / decode_token 解析出 user，写入 _current_user_var；
- 工具函数通过 get_mcp_user() 读取当前 user。
"""
import contextvars

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from app import models
from app.auth import _API_KEY_PREFIX, decode_token, resolve_api_key_user

# 当前 MCP 请求的 user（由中间件写入，工具读取）
_current_user_var: contextvars.ContextVar[models.User | None] = contextvars.ContextVar(
    "mcp_current_user", default=None
)


def _extract_api_key(request: Request) -> str | None:
    """从请求头提取 API 密钥：X-API-Key 头，或 Authorization: Bearer fin_*。"""
    x_api_key = request.headers.get("X-API-Key")
    if x_api_key:
        return x_api_key
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[len("Bearer "):]
        if token.startswith(_API_KEY_PREFIX):
            return token
    return None


def _extract_jwt(request: Request) -> str | None:
    """从 Authorization: Bearer 提取 JWT（非 fin_ 前缀的令牌）。"""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[len("Bearer "):]
        if not token.startswith(_API_KEY_PREFIX):
            return token
    return None


def resolve_user(db: Session, request: Request) -> models.User:
    """复用现有鉴权逻辑解析出 user，失败抛 401。与 get_current_user 同口径。"""
    raw_key = _extract_api_key(request)
    if raw_key:
        resolved = resolve_api_key_user(db, raw_key)
        if resolved is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "API 密钥无效或已吊销")
        return resolved[0]
    token = _extract_jwt(request)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "未登录或登录已过期")
    payload = decode_token(token)
    if payload is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "登录已过期，请重新登录")
    user = db.query(models.User).filter(models.User.id == payload.get("uid")).first()
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "用户不存在")
    return user


def get_mcp_user() -> models.User:
    """工具函数读取当前 MCP 请求的 user。未设置时抛 401（理论上中间件总会先设置）。"""
    user = _current_user_var.get()
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "未登录或登录已过期")
    return user


def set_mcp_user(user: models.User) -> None:
    """中间件写入当前 user。"""
    _current_user_var.set(user)
