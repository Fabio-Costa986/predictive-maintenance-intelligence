"""Integration tests against a real PostgreSQL (``docker compose up postgres``).

Deselected by default; run with ``pytest -m integration``. Connection settings
come from the PMI_DATABASE_* variables (see .env.example).
"""

from collections.abc import Iterator

import psycopg
import pytest

from predictive_maintenance.infrastructure.config import Settings
from predictive_maintenance.infrastructure.database.health import PostgresHealthCheck

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def settings() -> Settings:
    return Settings()


@pytest.fixture
def connection(settings: Settings) -> Iterator[psycopg.Connection]:
    with psycopg.connect(**settings.database_connection_kwargs()) as conn:
        yield conn
        conn.rollback()


def test_health_check_reports_database_available(settings: Settings) -> None:
    assert PostgresHealthCheck(settings).is_available() is True


def test_health_check_reports_wrong_credentials_as_unavailable(
    settings: Settings,
) -> None:
    wrong = settings.model_copy(update={"database_user": "nobody"})

    assert PostgresHealthCheck(wrong).is_available() is False


def test_server_runs_expected_major_version(connection: psycopg.Connection) -> None:
    row = connection.execute("SHOW server_version_num").fetchone()

    assert row is not None
    assert int(row[0]) // 10000 == 17


def test_database_uses_utf8_encoding(connection: psycopg.Connection) -> None:
    row = connection.execute("SHOW server_encoding").fetchone()

    assert row == ("UTF8",)


def test_write_and_read_within_transaction(connection: psycopg.Connection) -> None:
    connection.execute("CREATE TEMP TABLE probe (id int PRIMARY KEY, label text)")
    connection.execute("INSERT INTO probe VALUES (%s, %s)", (1, "motor-01"))

    row = connection.execute("SELECT label FROM probe WHERE id = %s", (1,)).fetchone()

    assert row == ("motor-01",)
