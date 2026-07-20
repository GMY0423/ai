"""
数据库模块
- campus_memes.json: 哈工程校园梗库
- internet_memes.json: 全网热梗库
- db_manager.py: 数据库管理核心
"""

from .db_manager import MemeDatabase, get_database

__all__ = ["MemeDatabase", "get_database"]
