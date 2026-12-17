from fastapi.testclient import TestClient

from predictive_maintenance.main import app

client = TestClient(app)


def test_health_endpoint_returns_200() -> None:
    response = client.get("/health")
    assert response.status_code == 200


def test_health_endpoint_returns_correct_status() -> None:
    response = client.get("/health")
    assert response.json()["status"] == "healthy"


def test_health_endpoint_returns_application_name() -> None:
    response = client.get("/health")
    assert response.json()["application"] == ("predictive-maintenance")


def test_health_endpoint_returns_version() -> None:
    response = client.get("/health")
    assert response.json()["version"] == "0.1.0"
