"""FastAPI 应用入口。"""

from __future__ import annotations

from typing import Optional

from fastapi import FastAPI

from tucky_engine.api.routes import register_routes
from tucky_engine.config import Settings
from tucky_engine.infrastructure.bootstrap import build_container


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    """创建应用实例。

    允许测试时注入独立配置，避免污染默认数据库文件。
    """
    active_settings = settings or Settings.from_env()
    container = build_container(active_settings)
    # MVP 阶段直接在应用创建时建表，避免依赖复杂的启动生命周期。
    container.memory_service.initialize()
    app = FastAPI(title="Tucky Engine MVP", version="0.1.0")
    app.state.container = container
    register_routes(app, container)
    return app


app = create_app()
