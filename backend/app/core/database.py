"""
数据库引擎 + 会话管理 — 生产级韧性升级。

特性：
- 连接池参数从 Settings 读取（可配置，不同部署场景可调）
- pool_pre_ping 连接预检（透明处理空闲断连）
- 启动重试机制（等待数据库容器就绪）
"""
import asyncio
import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=settings.DB_POOL_RECYCLE,
    pool_pre_ping=True,  # 从池中取连接前先 SELECT 1，确保连接未被数据库端断开
)

async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def check_db_ready(max_retries: int = 5, retry_delay: float = 2.0) -> None:
    """检查数据库是否就绪，失败时自动重试。

    用于应用启动时等待数据库容器准备好（Docker Compose 场景）。
    max_retries: 最大重试次数，默认 5 次
    retry_delay: 重试间隔秒数，默认 2 秒
    """
    for attempt in range(1, max_retries + 1):
        try:
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
            logger.info("数据库连接就绪 (尝试 %d/%d)", attempt, max_retries)
            return
        except Exception as e:
            if attempt < max_retries:
                logger.warning(
                    "数据库连接失败 (尝试 %d/%d): %s — %s 秒后重试...",
                    attempt, max_retries, e, retry_delay,
                )
                await asyncio.sleep(retry_delay)
            else:
                logger.error("数据库连接失败，已达最大重试次数 %d: %s", max_retries, e)
                raise


async def get_db() -> AsyncSession:
    """FastAPI 依赖注入 — 每个请求创建一个数据库会话，请求结束自动关闭"""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
