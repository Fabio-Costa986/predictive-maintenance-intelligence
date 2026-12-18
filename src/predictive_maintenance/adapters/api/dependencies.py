"""FastAPI dependency providers. Tests replace them via ``app.dependency_overrides``."""

from typing import Protocol

from predictive_maintenance.infrastructure.config import get_settings
from predictive_maintenance.infrastructure.database.health import PostgresHealthCheck


class HealthCheck(Protocol):
    def is_available(self) -> bool: ...


def get_database_health_check() -> HealthCheck:
    return PostgresHealthCheck(get_settings())
