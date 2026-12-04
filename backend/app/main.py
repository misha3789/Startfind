"""Точка входа: фабрика приложения FastAPI."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api.applications import router as applications_router
from .api.auth import router as auth_router
from .api.catalog import router as catalog_router
from .api.chat import router as chat_router
from .api.dashboard import router as dashboard_router
from .api.favorites import router as favorites_router
from .api.not_found import install_not_found_handler
from .api.notifications import router as notifications_router
from .api.recommendations import router as recommendations_router
from .api.portfolio import router as portfolio_router
from .api.profile import router as profile_router
from .api.project_catalog import router as project_catalog_router
from .api.project_tasks import router as project_tasks_router
from .api.projects import router as projects_router
from .api.specialists import router as specialists_router
from .api.team import router as team_router
from .telegram_bot import register_telegram_webhook, router as telegram_bot_router

from .config import Settings, get_settings
from .db import make_engine, make_session_factory
from .errors import install_handlers

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    engine = make_engine(settings.database_url)
    session_factory = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        try:
            if settings.telegram_webhook_url:
                try:
                    await register_telegram_webhook(settings)
                except Exception:
                    # Не выводим исключение: URL Bot API содержит секретный токен бота.
                    logger.warning("Не удалось зарегистрировать Telegram webhook. Проверьте настройки сервера.")
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Startfind API", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    install_handlers(app)
    install_not_found_handler(app)
    app.include_router(auth_router)
    app.include_router(catalog_router)
    app.include_router(profile_router)
    app.include_router(portfolio_router)
    app.include_router(projects_router)
    app.include_router(project_tasks_router)
    app.include_router(project_catalog_router)
    app.include_router(applications_router)
    app.include_router(specialists_router)
    app.include_router(team_router)
    app.include_router(dashboard_router)
    app.include_router(chat_router)
    app.include_router(notifications_router)
    app.include_router(favorites_router)
    app.include_router(recommendations_router)
    app.include_router(telegram_bot_router)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    return app


def app_factory() -> FastAPI:
    """Для запуска: uvicorn app.main:app_factory --factory"""
    return create_app()
