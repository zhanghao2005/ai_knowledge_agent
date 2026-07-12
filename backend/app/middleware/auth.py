"""
认证中间件 — 支持 JWT + API Key 双通道。

认证优先级:
1. X-API-Key 头 → API Key 验证
2. Authorization: Bearer <JWT> → JWT 解码 → 设置 request.state.token_payload
3. Authorization: Bearer <key> → API Key 验证（向后兼容）
4. 以上都不满足 → 401

白名单路径无需认证：/health*, /static/*, OPTIONS 预检请求, /api/v1/auth/*
"""
from __future__ import annotations

import logging

from jose import JWTError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import settings
from app.core.security import decode_token

logger = logging.getLogger(__name__)

_SKIP_AUTH_PREFIXES = ("/health", "/static", "/api/v1/auth")


class AuthMiddleware(BaseHTTPMiddleware):
    """双通道认证中间件 — JWT 优先，API Key 降级。"""

    async def dispatch(self, request: Request, call_next):
        # 认证开关关闭时跳过
        if not settings.AUTH_ENABLED:
            return await call_next(request)

        # OPTIONS 预检请求不拦截
        if request.method == "OPTIONS":
            return await call_next(request)

        # 白名单路径
        path = request.url.path
        if any(path.startswith(prefix) for prefix in _SKIP_AUTH_PREFIXES):
            return await call_next(request)

        # ── 通道 1：X-API-Key 头（API Key 认证）──
        api_key = request.headers.get("X-API-Key")
        if api_key:
            if api_key == settings.API_KEY:
                request.state.auth_method = "api_key"
                return await call_next(request)
            return self._unauthorized("API Key 无效")

        # ── 通道 2：Authorization: Bearer ──
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]

            # 尝试 JWT 解码
            try:
                payload = decode_token(token)
                request.state.auth_method = "jwt"
                request.state.token_payload = payload
                return await call_next(request)
            except JWTError:
                pass

            # JWT 解码失败 → 降级为 API Key
            if token == settings.API_KEY:
                request.state.auth_method = "api_key"
                return await call_next(request)

            return self._unauthorized("Token 无效或已过期")

        # ── 未提供任何认证凭据 ──
        return self._unauthorized("请提供认证凭据 (JWT Token 或 API Key)")

    def _unauthorized(self, message: str) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"code": 401, "message": message, "data": None},
        )
