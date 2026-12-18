from types import TracebackType
from typing import Any

import psycopg
import pytest

from predictive_maintenance.infrastructure.config import Settings
from predictive_maintenance.infrastructure.database.health import PostgresHealthCheck


class FakeConnection:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    def execute(self, query: str) -> None:
        self.queries.append(query)


def make_settings() -> Settings:
    return Settings(_env_file=None, database_host="db.test")  # type: ignore[call-arg]


def test_reports_available_when_query_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    connection = FakeConnection()
    received: dict[str, Any] = {}

    def fake_connect(**kwargs: Any) -> FakeConnection:
        received.update(kwargs)
        return connection

    monkeypatch.setattr(psycopg, "connect", fake_connect)

    assert PostgresHealthCheck(make_settings()).is_available() is True
    assert connection.queries == ["SELECT 1"]
    assert received["host"] == "db.test"


def test_reports_unavailable_when_connection_fails(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def failing_connect(**kwargs: Any) -> FakeConnection:
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(psycopg, "connect", failing_connect)

    assert PostgresHealthCheck(make_settings()).is_available() is False
    assert "connection refused" in caplog.text
