"""
限流中间件 — 基于 IP 的滑动窗口计数器。

当前使用内存存储（单进程），生产环境可切换为 Redis 实现。
架构已预留接口：只需替换 store 实现即可无缝切换。
"""
from __future__ import annotations

import time
from collections import defaultdict
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import settings


class RateLimitStore:
    """限流存储接口 — 内存实现。

    生产环境替换为 Redis 版只需实现相同的 record() / is_limited() 方法。
    """

    def __init__(self) -> None:
        self._windows: dict[str, list[float]] = defaultdict(list)

    def _cleanup(self, key: str, now: float, window_seconds: float) -> None:
        """清理过期记录"""
        cutoff = now - window_seconds
        self._windows[key] = [t for t in self._windows[key] if t > cutoff]
        if not self._windows[key]:
            del self._windows[key]

    def is_limited(self, key: str, limit: int, window_seconds: float = 60.0) -> bool:
        """检查是否超出限制，顺便清理过期记录。"""
        now = time.time()
        self._cleanup(key, now, window_seconds)
        return len(self._windows[key]) >= limit

    def record(self, key: str) -> None:
        """记录一次请求"""
        self._windows[key].append(time.time())


class RateLimitMiddleware(BaseHTTPMiddleware):
    """基于 IP 的请求限流中间件。

    通过 X-Forwarded-For 或 client.host 获取客户端 IP。
    超限返回 429 Too Many Requests。
    """

    def __init__(self, app, **kwargs):
        super().__init__(app)
        self.store = RateLimitStore()

    def _get_client_ip(self, request: Request) -> str:
        """获取客户端真实 IP，优先从反向代理头获取"""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip.strip()
        host = request.client.host if request.client else "unknown"
        return host

    async def dispatch(self, request: Request, call_next):
        # 开关关闭时跳过限流检查
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        # 可对特定路径放宽限制（如 health 检查）
        if request.url.path in ("/health", "/health/db"):
            return await call_next(request)

        ip = self._get_client_ip(request)

        if self.store.is_limited(ip, settings.RATE_LIMIT_PER_MINUTE):
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": "60"},
                content={
                    "code": 429,
                    "message": f"请求过于频繁，请稍后重试（每分钟最多 {settings.RATE_LIMIT_PER_MINUTE} 次请求）",
                    "data": None,
                },
            )

        self.store.record(ip)
        return await call_next(request)
