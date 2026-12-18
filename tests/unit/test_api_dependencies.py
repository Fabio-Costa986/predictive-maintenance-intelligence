from predictive_maintenance.adapters.api.dependencies import get_database_health_check
from predictive_maintenance.infrastructure.database.health import PostgresHealthCheck


def test_database_health_check_provider_returns_postgres_check() -> None:
    assert isinstance(get_database_health_check(), PostgresHealthCheck)
