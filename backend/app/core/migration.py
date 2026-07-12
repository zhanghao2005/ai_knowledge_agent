"""
启动时自动执行数据库迁移。

通过 subprocess 调用 `alembic upgrade head`，与手动执行完全一致，
且避免在已运行的 async 事件循环中嵌套 asyncio.run() 的冲突。
部署时无需额外操作，应用启动即自动将数据库 schema 更新到最新版本。
"""
from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


def run_migrations() -> None:
    """执行所有待处理的数据库迁移到最新版本。

    使用 subprocess 调用 alembic CLI，与在终端手动运行等效。
    失败时抛出异常，阻止应用启动（fail-fast）。
    """
    backend_dir = Path(__file__).parent.parent.parent
    alembic_ini = backend_dir / "alembic.ini"

    if not alembic_ini.exists():
        logger.warning("alembic.ini 未找到，跳过自动迁移")
        return

    logger.info("正在检查数据库迁移...")
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(backend_dir),
        capture_output=True,
        text=True,
        timeout=60,  # 迁移最长时间 60 秒
    )

    if result.returncode != 0:
        logger.error("数据库迁移失败:\n%s", result.stderr)
        raise RuntimeError(f"数据库迁移失败: {result.stderr}")

    # 打印迁移输出（哪些 revision 被执行了）
    for line in result.stdout.strip().splitlines():
        logger.info("迁移 | %s", line)

    logger.info("数据库迁移检查完成（已是最新版本）")
