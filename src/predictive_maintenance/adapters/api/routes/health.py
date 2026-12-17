"""Liveness endpoint."""

from fastapi import APIRouter

from predictive_maintenance.infrastructure.config import get_settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "healthy",
        "application": settings.app_name,
        "version": settings.app_version,
    }
