"""
安全响应头中间件。

为所有 HTTP 响应添加标准安全头，防御常见 Web 攻击：
- X-Content-Type-Options: 禁止 MIME 嗅探
- X-Frame-Options: 防止点击劫持
- X-XSS-Protection: 启用浏览器 XSS 过滤器
- Strict-Transport-Security: 强制 HTTPS（仅生产环境）
- Cache-Control / Pragma: 禁止缓存敏感页面（API 路由）
"""
from __future__ import annotations

from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import settings


class SecurityHeadersMiddleware:
    """为所有响应添加安全头。

    使用纯 ASGI 中间件（非 BaseHTTPMiddleware），零额外开销。
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_security_headers(message: dict) -> None:
            if message["type"] == "http.response.start":
                headers = dict(message.get("headers", []))

                # 禁止 MIME 类型嗅探
                headers.setdefault(
                    b"x-content-type-options", b"nosniff"
                )
                # 禁止页面被嵌入 iframe（防点击劫持）
                headers.setdefault(
                    b"x-frame-options", b"DENY"
                )
                # 启用浏览器内置 XSS 过滤器
                headers.setdefault(
                    b"x-xss-protection", b"1; mode=block"
                )
                # Referrer 策略：同源时发送完整 URL，跨域只发 origin
                headers.setdefault(
                    b"referrer-policy", b"strict-origin-when-cross-origin"
                )

                # 生产环境强制 HSTS（半年有效期）
                if settings.ENV == "prod":
                    headers.setdefault(
                        b"strict-transport-security",
                        b"max-age=15552000; includeSubDomains",
                    )

                # API 路径禁用缓存
                path = scope.get("path", "")
                if path.startswith("/api/"):
                    headers.setdefault(b"cache-control", b"no-store, max-age=0")
                    headers.setdefault(b"pragma", b"no-cache")

                message["headers"] = [(k, v) for k, v in headers.items()]

            await send(message)

        await self.app(scope, receive, send_with_security_headers)
