"""
集中日志配置模块

目的：在项目根目录统一写入 `relocation_system.log`，避免多处重复配置导致日志分散。

用法：
- from logging_config import get_logger
- logger = get_logger('module_name')
"""

import logging
from path_config import root_path

_initialized = False

def configure_logging():
    """初始化全局日志配置到项目根目录的单一文件。"""
    global _initialized
    if _initialized:
        return
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        filename=root_path('relocation_system.log')
    )
    _initialized = True

def get_logger(name: str) -> logging.Logger:
    """获取按统一配置初始化的模块日志器。"""
    configure_logging()
    return logging.getLogger(name)