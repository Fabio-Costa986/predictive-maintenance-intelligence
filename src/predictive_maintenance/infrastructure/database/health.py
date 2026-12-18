"""Connectivity check for the PostgreSQL database."""

import logging

import psycopg

from predictive_maintenance.infrastructure.config import Settings

logger = logging.getLogger(__name__)


class PostgresHealthCheck:
    """Reports whether PostgreSQL accepts connections and answers a query."""

    def __init__(self, settings: Settings) -> None:
        self._connection_kwargs = settings.database_connection_kwargs()

    def is_available(self) -> bool:
        try:
            with psycopg.connect(**self._connection_kwargs) as connection:
                connection.execute("SELECT 1")
        except psycopg.Error as error:
            logger.warning("PostgreSQL health check failed: %s", error)
            return False
        return True
