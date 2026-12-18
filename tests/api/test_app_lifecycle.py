import pytest
from fastapi.testclient import TestClient

from predictive_maintenance import main


def test_shutdown_releases_database_connections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(main, "dispose_session_factory", lambda: calls.append("x"))

    with TestClient(main.app):  # runs the lifespan: startup, then shutdown
        assert calls == []

    assert calls == ["x"]
