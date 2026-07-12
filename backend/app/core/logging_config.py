"""
结构化日志配置。

特性：
- dev 环境：控制台输出可读文本，方便开发调试
- staging/prod 环境：控制台输出结构化 JSON，接入日志聚合系统
- 文件日志始终输出 JSON
- request_id 通过 Filter 机制注入到所有日志记录
- 使用 json 模块序列化，正确处理特殊字符（引号、换行等）
"""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.middleware.request_id import RequestIDFilter


class JSONFormatter(logging.Formatter):
    """结构化 JSON 日志格式化器。

    输出单行 JSON，字段包括：
    - timestamp: ISO 8601 带时区
    - level: 日志级别
    - logger: logger 名称
    - message: 格式化后的日志消息
    - request_id: 从 ContextVar 注入（由 RequestIDFilter 提供）
    - extra: 通过 logger.info(msg, extra={...}) 传入的额外字段
    """

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
        }
        # 如果业务代码传了 extra 字段，合并进来（排除 LogRecord 内置属性）
        for key, value in record.__dict__.items():
            if key not in {
                "name", "msg", "args", "created", "exc_info", "exc_text",
                "filename", "funcName", "levelname", "levelno", "lineno",
                "module", "msecs", "pathname", "process", "processName",
                "relativeCreated", "stack_info", "thread", "threadName",
                "request_id", "message",
            }:
                log_entry.setdefault("extra", {})[key] = value
        return json.dumps(log_entry, ensure_ascii=False, default=str)


def setup_logging() -> None:
    """初始化全局日志配置。在应用启动时调用一次。"""

    logs_dir = Path(__file__).parent.parent.parent / "logs"
    logs_dir.mkdir(exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
    root_logger.handlers.clear()

    # ── 控制台处理器 ──
    console_handler = logging.StreamHandler(sys.stdout)
    if settings.ENV == "dev":
        # 开发环境：可读文本格式
        console_format = (
            "%(asctime)s | %(levelname)-7s | %(name)s | "
            "request_id=%(request_id)s | %(message)s"
        )
        console_handler.setFormatter(logging.Formatter(console_format))
    else:
        # staging/prod：JSON 格式
        console_handler.setFormatter(JSONFormatter())
    console_handler.addFilter(RequestIDFilter())
    root_logger.addHandler(console_handler)

    # ── 文件处理器（始终 JSON）──
    file_handler = logging.FileHandler(logs_dir / "app.log", encoding="utf-8")
    file_handler.setFormatter(JSONFormatter())
    file_handler.addFilter(RequestIDFilter())
    root_logger.addHandler(file_handler)

    # 屏蔽过于啰嗦的第三方库日志
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("watchfiles").setLevel(logging.WARNING)

    logging.getLogger(__name__).info("日志系统初始化完成")
