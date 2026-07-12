"""
FastAPI 应用入口。

启动命令：uvicorn app.main:app --reload
"""
import asyncio
import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine, check_db_ready
from app.core.exceptions import BusinessException
from app.core.migration import run_migrations
from app.core.logging_config import setup_logging
from app.middleware.auth import AuthMiddleware
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_limit import RequestSizeLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.schemas.response import APIResponse

# ── 日志初始化 ──
setup_logging()
logger = logging.getLogger(__name__)

# 全局：正在处理中的请求计数 + 关闭标志
_active_requests = 0
_shutting_down = False


# ============================================================
# 应用生命周期
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭时的资源管理 — 生产级优雅关闭"""
    global _shutting_down

    # ── 启动时 ──
    await check_db_ready(max_retries=5, retry_delay=2.0)
    logger.info("数据库连接成功 | %s", settings.DATABASE_URL.split("@")[-1])

    # 自动执行数据库迁移
    run_migrations()

    # 注册内置工具到全局 ToolRegistry
    from app.tools import ToolRegistry
    from app.tools.builtin import CalculatorTool, CurrentTimeTool, WeatherMockTool
    _registry = ToolRegistry.get_instance()
    _registry.register_many([
        CalculatorTool(),
        CurrentTimeTool(),
        WeatherMockTool(),
    ])
    logger.info("内置工具已注册 | %s", _registry.list_names())

    logger.info(
        "应用启动完成 | env=%s | %s",
        settings.ENV,
        "认证已开启" if settings.AUTH_ENABLED else "认证已关闭",
    )
    yield

    # ── 关闭时（优雅关闭）──
    _shutting_down = True
    logger.info("收到关闭信号，等待 %d 个进行中请求完成...", _active_requests)

    # 等待进行中的请求完成（带超时）
    deadline = time.time() + settings.SHUTDOWN_TIMEOUT
    while _active_requests > 0 and time.time() < deadline:
        await asyncio.sleep(0.5)

    if _active_requests > 0:
        logger.warning(
            "关闭超时（%d秒），强制结束 %d 个进行中请求",
            settings.SHUTDOWN_TIMEOUT, _active_requests,
        )
    else:
        logger.info("所有进行中请求已完成，开始释放资源")

    await engine.dispose()
    logger.info("数据库连接池已释放 — 应用已关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# 中间件注册顺序（先添加=内层，后添加=外层）：
# 1. RequestIDMiddleware — 最内层，为每个请求生成 request_id
app.add_middleware(RequestIDMiddleware)

# 2. AuthMiddleware — 认证层，校验 API Key
app.add_middleware(AuthMiddleware)

# 3. RateLimitMiddleware — 中间层，基于 IP 限流（防止暴力破解）
app.add_middleware(RateLimitMiddleware)

# 4. RequestSizeLimitMiddleware — 拦截超大请求（10MB 限制）
app.add_middleware(RequestSizeLimitMiddleware)

# 5. CORSMiddleware — 确保所有响应（含 401/413/429）都有 CORS 头
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# 6. SecurityHeadersMiddleware — 最外层，所有响应统一添加安全头
app.add_middleware(SecurityHeadersMiddleware)

# ── 注册 v1 路由（必须在静态文件之前）──
from app.api.v1.router import router as v1_router
app.include_router(v1_router)

# ============================================================
# 请求日志中间件
# ============================================================

@app.middleware("http")
async def log_requests(request: Request, call_next):
    global _active_requests

    # 如果正在关闭，拒绝新请求
    if _shutting_down:
        return JSONResponse(
            status_code=503,
            content={
                "code": 503,
                "message": "服务正在关闭，请稍后重试",
                "data": None,
            },
        )

    _active_requests += 1
    start_time = time.time()

    try:
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000
        request_id = getattr(request.state, "request_id", "-")
        logger.info(
            "%s %s -> %s | %.2fms | %s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            request_id,
        )
        return response
    finally:
        _active_requests -= 1


# ============================================================
# 全局异常处理器
# ============================================================

@app.exception_handler(BusinessException)
async def business_exception_handler(request: Request, exc: BusinessException):
    request_id = getattr(request.state, "request_id", "-")
    logger.warning("业务异常 | %s | code=%s | %s", request_id, exc.code, exc.message)
    return JSONResponse(
        status_code=exc.code,
        content=APIResponse.error(code=exc.code, message=exc.message).model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """统一 Pydantic 请求验证错误为 API 标准格式"""
    request_id = getattr(request.state, "request_id", "-")
    # 提取第一个验证错误的信息，避免暴露内部结构
    first_error = exc.errors()[0] if exc.errors() else {"msg": "请求参数不合法"}
    field = ".".join(str(loc) for loc in first_error.get("loc", []))
    message = f"{field}: {first_error.get('msg', '验证失败')}" if field else first_error.get("msg", "验证失败")
    logger.warning("请求验证失败 | %s | %s", request_id, message)
    return JSONResponse(
        status_code=422,
        content=APIResponse.error(code=422, message=message).model_dump(),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "-")
    logger.exception("未捕获异常 | %s | %s", request_id, str(exc))
    return JSONResponse(
        status_code=500,
        content=APIResponse.error(code=500, message="服务器内部错误").model_dump(),
    )


# ============================================================
# 端点
# ============================================================

@app.get("/health")
async def health_check():
    return APIResponse.success(
        data={"app": settings.APP_NAME, "version": settings.APP_VERSION}
    )


@app.get("/health/db")
async def health_db():
    """数据库连通性检查"""
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT version()"))
            db_version = result.scalar()
        return APIResponse.success(data={"db_version": db_version})
    except Exception as e:
        return APIResponse.error(code=500, message=f"数据库连接失败: {str(e)}")


@app.get("/health/error-demo")
async def error_demo():
    from app.core.exceptions import NotFoundException
    raise NotFoundException(message="这是一个测试错误，验证异常处理器是否生效")
