"""Liveness and readiness endpoints.

* ``/health`` (liveness): the process is up. Does not touch dependencies, so a
  database outage does not get the container restarted.
* ``/health/ready`` (readiness): the application can serve requests, i.e. its
  dependencies (PostgreSQL) are reachable. Returns 503 otherwise.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from predictive_maintenance.adapters.api.dependencies import (
    HealthCheck,
    get_database_health_check,
)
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


@router.get(
    "/health/ready",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "Not ready"}},
)
def readiness_check(
    response: Response,
    database: Annotated[HealthCheck, Depends(get_database_health_check)],
) -> dict[str, str | dict[str, str]]:
    database_up = database.is_available()
    if not database_up:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ready" if database_up else "not_ready",
        "checks": {"database": "up" if database_up else "down"},
    }
