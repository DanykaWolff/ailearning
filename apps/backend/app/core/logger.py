import logging
import sys

from loguru import logger

from app.core.config import settings


class InterceptHandler(logging.Handler):
    """
    劫持原生 logging 模块的日志，将其转交到 loguru 处理。
    主要用于将 uvicorn、fastapi 的底层日志统一格式化。
    """
    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


def setup_logging() -> None:
    # 1. 劫持所有标准库 logger 到我们的 InterceptHandler
    logging.root.handlers = [InterceptHandler()]
    logging.root.setLevel(settings.LOG_LEVEL)
    
    # 移除现有所有的 logger 处理器，强行交给根 logger 也就是 InterceptHandler 处理
    for name in logging.root.manager.loggerDict.keys():
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True

    # 2. 配置 Loguru
    logger.remove()
    
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "trace_id={extra[trace_id]} | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    # 控制台保持彩色文本输出
    logger.add(
        sys.stderr,
        level=settings.LOG_LEVEL,
        enqueue=True,
        backtrace=settings.DEBUG,
        diagnose=settings.DEBUG,
        format=log_format,
    )

    # 本地文件输出 (关闭 JSON，开启颜色，以便 Frontail 网页端能显示绝美的彩色排版)
    logger.add(
        "logs/eduplay.log",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        level=settings.LOG_LEVEL,
        enqueue=True,
        serialize=False,           # <--- 关闭 JSON 序列化，恢复人类可读的排版
        colorize=True,             # <--- 强制开启 ANSI 颜色代码，Frontail 会将其渲染为网页彩色
        backtrace=settings.DEBUG,
        diagnose=settings.DEBUG,
        format=log_format,
    )

    logger.configure(extra={"trace_id": "-"})


def bind_trace_logger(trace_id: str):
    return logger.bind(trace_id=trace_id)
