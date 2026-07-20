"""
UI前端模块
- index.html: 前端交互页面
- app.py: Flask后端API服务
"""

from .app import run_server, app

__all__ = ["run_server", "app"]
