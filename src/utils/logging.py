"""
日志配置模块
"""
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

# 默认日志配置
DEFAULT_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'


def setup_logging(
    log_level: str = 'INFO',
    log_format: Optional[str] = None,
    log_file: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """
    设置日志配置

    Args:
        log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: 日志格式
        log_file: 日志文件路径
        max_bytes: 单个日志文件最大字节数
        backup_count: 日志文件备份数量
    """
    if log_format is None:
        log_format = DEFAULT_FORMAT

    # 创建logger
    logger = logging.getLogger('stock_analysis')
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # 避免重复添加handler
    if logger.handlers:
        return logger

    # 创建控制台handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    console_formatter = logging.Formatter(log_format)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # 创建文件handler（如果指定了日志文件）
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # 使用RotatingFileHandler限制日志文件大小
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, log_level.upper(), logging.INFO))
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str = 'stock_analysis') -> logging.Logger:
    """
    获取logger
    """
    return logging.getLogger(f'stock_analysis.{name}')


class LoggerMixin:
    """Logger混入类"""

    @property
    def logger(self) -> logging.Logger:
        """获取logger"""
        return get_logger(self.__class__.__name__)
