"""Composition root: assembles adapters and infrastructure into the application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from predictive_maintenance.adapters.api.dependencies import dispose_session_factory
from predictive_maintenance.adapters.api.errors import register_error_handlers
from predictive_maintenance.adapters.api.routes import equipment, health
from predictive_maintenance.infrastructure.config import get_settings


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    dispose_session_factory()


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_title,
        description=settings.app_description,
        version=settings.app_version,
        lifespan=lifespan,
    )
    register_error_handlers(application)
    application.include_router(health.router)
    application.include_router(equipment.router)
    return application


app = create_app()
