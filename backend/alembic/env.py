"""
Alembic 迁移环境配置。

- 从 app.core.config 读取数据库 URL（而非 alembic.ini 硬编码）
- 使用异步引擎连接数据库
- 自动扫描所有 ORM 模型的 MetaData，生成迁移脚本
"""
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.models.db.base import Base

# 导入所有 ORM 模型 — 确保它们的 MetaData 注册到 Base 上
import app.models.db.document    # noqa: F401
import app.models.db.chunk       # noqa: F401
import app.models.db.conversation  # noqa: F401
import app.models.db.agent       # noqa: F401
import app.models.db.user        # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """离线模式 — 生成 SQL 脚本，不连接数据库"""
    context.configure(
        url=settings.DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    """在给定连接上执行迁移"""
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """在线模式 — 连接真实数据库执行迁移"""
    connectable = create_async_engine(settings.DATABASE_URL, poolclass=None)

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
