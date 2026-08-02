"""
统一日志模块

提供带时间戳、进程名/PID、模块名，同时输出到控制台和滚动文件的日志能力。

为便于从历史 print 代码迁移，提供 log() 便捷函数，按消息前缀自动选择级别：
- 以 ❌ 开头 -> error
- 以 ⚠️ 开头 -> warning
- 其余        -> info

注意：多进程同时写同一个日志文件时，日志轮转可能存在竞争，属于已知限制。
"""

import logging
import os
from logging.handlers import TimedRotatingFileHandler

from config import LOG_DIR, LOG_LEVEL

_FORMATTER = logging.Formatter(
    "%(asctime)s | %(levelname)-7s | %(processName)s(PID %(process)d) | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

_ROOT_LOGGER: logging.Logger | None = None


def _create_console_handler() -> logging.Handler:
    handler = logging.StreamHandler()
    handler.setFormatter(_FORMATTER)
    return handler


def _create_file_handler() -> logging.Handler | None:
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        handler = TimedRotatingFileHandler(
            os.path.join(LOG_DIR, "newssend.log"),
            when="midnight",
            backupCount=14,
            encoding="utf-8",
        )
        handler.setFormatter(_FORMATTER)
        return handler
    except Exception:
        return None


def get_logger(name: str = "newssend") -> logging.Logger:
    """获取统一配置的 logger；同名的子 logger 会自动向根 logger 传播"""
    global _ROOT_LOGGER
    if _ROOT_LOGGER is None:
        _ROOT_LOGGER = logging.getLogger("newssend")
        _ROOT_LOGGER.setLevel(LOG_LEVEL)
        _ROOT_LOGGER.addHandler(_create_console_handler())
        file_handler = _create_file_handler()
        if file_handler:
            _ROOT_LOGGER.addHandler(file_handler)
    return logging.getLogger(name)


def log(message: str):
    """便捷日志函数：按消息前缀自动选择级别"""
    logger = get_logger()
    if message.startswith("❌"):
        logger.error(message)
    elif message.startswith("⚠️"):
        logger.warning(message)
    else:
        logger.info(message)
