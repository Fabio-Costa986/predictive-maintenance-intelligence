from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from predictive_maintenance.adapters.api.dependencies import get_database_health_check
from predictive_maintenance.main import app


class StubHealthCheck:
    def __init__(self, available: bool) -> None:
        self.available = available

    def is_available(self) -> bool:
        return self.available


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield TestClient(app)
    app.dependency_overrides.clear()


def use_database(available: bool) -> None:
    app.dependency_overrides[get_database_health_check] = lambda: StubHealthCheck(
        available
    )


def test_ready_when_database_is_up(client: TestClient) -> None:
    use_database(available=True)

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "checks": {"database": "up"}}


def test_not_ready_when_database_is_down(client: TestClient) -> None:
    use_database(available=False)

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "checks": {"database": "down"}}


def test_liveness_does_not_depend_on_database(client: TestClient) -> None:
    use_database(available=False)

    assert client.get("/health").status_code == 200
