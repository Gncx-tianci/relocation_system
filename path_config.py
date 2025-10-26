"""
搬迁方案软件系统 - 路径配置模块

集中路径配置：确保项目可在不同机器上用相对路径运行。

提供两个辅助函数：
- rs_path(*parts): 指向 relocation_system 目录下的路径
- root_path(*parts): 指向项目根目录（包含 data1/data2/data3、secure_data 等）
"""

from pathlib import Path

# relocation_system 目录
RS_DIR = Path(__file__).resolve().parent

# 项目根目录（relocation_system 的父级）
PROJECT_ROOT = RS_DIR.parent


def rs_path(*parts) -> str:
    """构造 relocation_system 目录下的相对安全路径（返回绝对路径字符串）。"""
    return str(RS_DIR.joinpath(*parts))


def root_path(*parts) -> str:
    """构造项目根目录下的相对安全路径（返回绝对路径字符串）。"""
    return str(PROJECT_ROOT.joinpath(*parts))