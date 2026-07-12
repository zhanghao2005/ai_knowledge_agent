"""
请求体大小限制中间件。

通过 Content-Length 头部在读取 body 之前拦截超大请求，
避免内存耗尽攻击。超限返回 413 Payload Too Large。

限制仅应用于 API 路由，静态文件和 health 检查不受限制。
"""
from __future__ import annotations

from starlette.types import ASGIApp, Receive, Scope, Send

# 默认最大请求体大小：10 MB
_MAX_BODY_SIZE = 10 * 1024 * 1024

# 不受限制的路径前缀
_SKIP_PREFIXES = ("/static", "/health")


class RequestSizeLimitMiddleware:
    """ASGI 中间件：根据 Content-Length 头拒绝超大请求。"""

    def __init__(self, app: ASGIApp, max_body_size: int = _MAX_BODY_SIZE) -> None:
        self.app = app
        self.max_body_size = max_body_size

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")

        # 白名单路径不受限制
        if any(path.startswith(prefix) for prefix in _SKIP_PREFIXES):
            await self.app(scope, receive, send)
            return

        # 读取 Content-Length 头部
        content_length = 0
        for header_name, header_value in scope.get("headers", []):
            if header_name == b"content-length":
                try:
                    content_length = int(header_value)
                except ValueError:
                    content_length = 0
                break

        if content_length > self.max_body_size:
            # 直接返回 413，不读取 body
            await send({
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                ],
            })
            await send({
                "type": "http.response.body",
                "body": (
                    '{"code":413,"message":"请求体过大，最大允许 10MB","data":null}'
                ).encode("utf-8"),
            })
            return

        await self.app(scope, receive, send)
