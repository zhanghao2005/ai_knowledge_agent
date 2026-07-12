"""
请求追踪中间件。

功能：
1. 从请求头 X-Request-ID 提取 request_id（客户端传就用客户端的）
2. 没有则自动生成一个 UUID
3. 存储到 request.state 和 ContextVar 中（供日志系统使用）
4. 在响应头中返回 X-Request-ID
"""
import contextvars
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# 上下文变量 — 让日志 Filter 能取到当前请求的 request_id
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="-"
)


class RequestIDFilter:
    """日志 Filter — 把 ContextVar 中的 request_id 注入 LogRecord"""

    def filter(self, record):
        record.request_id = request_id_var.get()
        return True


class RequestIDMiddleware(BaseHTTPMiddleware):
    """注入并透传 request_id 的中间件"""

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        request_id_var.set(request_id)

        response: Response = await call_next(request)

        response.headers["X-Request-ID"] = request_id
        return response
