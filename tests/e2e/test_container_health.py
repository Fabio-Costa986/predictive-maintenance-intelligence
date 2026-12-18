"""Smoke tests against the running container (``docker compose up``).

Deselected by default; run with ``pytest -m container`` while the stack is up.
The target URL comes from ``PMI_BASE_URL`` (default http://localhost:8000).
"""

import os
from collections.abc import Iterator

import httpx
import pytest

pytestmark = pytest.mark.container

BASE_URL = os.environ.get("PMI_BASE_URL", "http://localhost:8000")


@pytest.fixture(scope="module")
def client() -> Iterator[httpx.Client]:
    with httpx.Client(base_url=BASE_URL, timeout=5.0) as http_client:
        yield http_client


def test_container_health_returns_200(client: httpx.Client) -> None:
    response = client.get("/health")
    assert response.status_code == 200


def test_container_health_payload(client: httpx.Client) -> None:
    assert client.get("/health").json() == {
        "status": "healthy",
        "application": "predictive-maintenance",
        "version": "0.1.0",
    }


def test_container_is_ready_with_database(client: httpx.Client) -> None:
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "checks": {"database": "up"}}


def test_container_serves_openapi_schema(client: httpx.Client) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["title"] == "Predictive Maintenance Intelligence"
