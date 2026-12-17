"""Composition root: assembles adapters and infrastructure into the application."""

from fastapi import FastAPI

from predictive_maintenance.adapters.api.routes import health
from predictive_maintenance.infrastructure.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_title,
        description=settings.app_description,
        version=settings.app_version,
    )
    application.include_router(health.router)
    return application


app = create_app()
