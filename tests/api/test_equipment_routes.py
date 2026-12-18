"""HTTP contract of /api/v1/equipment, with an in-memory unit of work."""

from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from support.fakes import FakeUnitOfWork, InMemoryEquipmentRepository

from predictive_maintenance.adapters.api.dependencies import get_equipment_service
from predictive_maintenance.application.equipment.service import EquipmentService
from predictive_maintenance.main import app

BASE = "/api/v1/equipment"


@pytest.fixture
def client() -> Iterator[TestClient]:
    uow = FakeUnitOfWork(InMemoryEquipmentRepository())
    app.dependency_overrides[get_equipment_service] = lambda: EquipmentService(
        lambda: uow
    )
    yield TestClient(app)
    app.dependency_overrides.clear()


def payload(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "tag": "MTR-001",
        "name": "Conveyor motor",
        "equipment_type": "motor",
        "criticality": "high",
        "location": "Plant A / Line 2",
        "installed_on": "2021-03-15",
    }
    body.update(overrides)
    return body


def create(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = client.post(BASE, json=payload(**overrides))
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


# --- POST /equipment ----------------------------------------------------------


def test_register_returns_201_with_location_and_body(client: TestClient) -> None:
    response = client.post(BASE, json=payload(tag="mtr-001"))

    assert response.status_code == 201
    body = response.json()
    assert response.headers["Location"] == f"{BASE}/{body['id']}"
    assert body["tag"] == "MTR-001"
    assert body["status"] == "active"
    assert body["installed_on"] == "2021-03-15"
    assert body["created_at"] == body["updated_at"]


def test_register_applies_default_criticality(client: TestClient) -> None:
    body = payload()
    del body["criticality"]

    assert client.post(BASE, json=body).json()["criticality"] == "medium"


def test_register_duplicate_tag_returns_409(client: TestClient) -> None:
    create(client, tag="MTR-001")

    response = client.post(BASE, json=payload(tag="mtr-001"))

    assert response.status_code == 409
    assert "MTR-001" in response.json()["detail"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("tag", "bad tag"),
        ("name", "   "),
        ("installed_on", "2999-01-01"),
    ],
)
def test_register_domain_rule_violation_returns_422(
    client: TestClient, field: str, value: str
) -> None:
    response = client.post(BASE, json=payload(**{field: value}))

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


@pytest.mark.parametrize(
    "body",
    [
        payload(equipment_type="toaster"),
        payload(criticality="extreme"),
        payload(installed_on="not-a-date"),
        payload(unexpected="field"),
        {"tag": "MTR-001"},
    ],
)
def test_register_malformed_request_returns_422(
    client: TestClient, body: dict[str, Any]
) -> None:
    assert client.post(BASE, json=body).status_code == 422


# --- GET ----------------------------------------------------------------------


def test_get_returns_equipment(client: TestClient) -> None:
    created = create(client)

    response = client.get(f"{BASE}/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_equipment_returns_404(client: TestClient) -> None:
    assert client.get(f"{BASE}/{uuid4()}").status_code == 404


def test_get_with_invalid_id_returns_422(client: TestClient) -> None:
    assert client.get(f"{BASE}/not-a-uuid").status_code == 422


def test_list_is_ordered_by_tag_and_filters_by_status(client: TestClient) -> None:
    create(client, tag="PMP-002", equipment_type="pump")
    first = create(client, tag="CMP-001", equipment_type="compressor")
    client.put(f"{BASE}/{first['id']}/status", json={"status": "inactive"})

    all_tags = [e["tag"] for e in client.get(BASE).json()]
    active = client.get(BASE, params={"status": "active"}).json()

    assert all_tags == ["CMP-001", "PMP-002"]
    assert [e["tag"] for e in active] == ["PMP-002"]


def test_list_empty(client: TestClient) -> None:
    assert client.get(BASE).json() == []


def test_list_with_unknown_status_returns_422(client: TestClient) -> None:
    assert client.get(BASE, params={"status": "broken"}).status_code == 422


# --- PATCH ----------------------------------------------------------------------


def test_patch_changes_only_given_fields(client: TestClient) -> None:
    created = create(client)

    response = client.patch(f"{BASE}/{created['id']}", json={"criticality": "low"})

    assert response.status_code == 200
    body = response.json()
    assert body["criticality"] == "low"
    assert body["name"] == created["name"]
    assert body["location"] == created["location"]
    assert body["tag"] == created["tag"]


def test_patch_null_clears_optional_fields(client: TestClient) -> None:
    created = create(client)

    body = client.patch(
        f"{BASE}/{created['id']}", json={"location": None, "installed_on": None}
    ).json()

    assert body["location"] is None
    assert body["installed_on"] is None


@pytest.mark.parametrize("field", ["name", "criticality"])
def test_patch_null_required_field_returns_422(client: TestClient, field: str) -> None:
    created = create(client)

    response = client.patch(f"{BASE}/{created['id']}", json={field: None})

    assert response.status_code == 422


@pytest.mark.parametrize("field", ["tag", "equipment_type", "status"])
def test_patch_cannot_change_identity_or_status(client: TestClient, field: str) -> None:
    created = create(client)

    response = client.patch(f"{BASE}/{created['id']}", json={field: "x"})

    assert response.status_code == 422


def test_patch_unknown_equipment_returns_404(client: TestClient) -> None:
    assert client.patch(f"{BASE}/{uuid4()}", json={"name": "x"}).status_code == 404


# --- PUT /status ----------------------------------------------------------------


def test_change_status(client: TestClient) -> None:
    created = create(client)

    response = client.put(
        f"{BASE}/{created['id']}/status", json={"status": "under_maintenance"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "under_maintenance"


def test_invalid_transition_returns_409(client: TestClient) -> None:
    created = create(client)
    url = f"{BASE}/{created['id']}/status"
    client.put(url, json={"status": "decommissioned"})

    response = client.put(url, json={"status": "active"})

    assert response.status_code == 409
    assert "decommissioned" in response.json()["detail"]


def test_decommissioned_equipment_cannot_be_edited(client: TestClient) -> None:
    created = create(client)
    client.put(f"{BASE}/{created['id']}/status", json={"status": "decommissioned"})

    response = client.patch(f"{BASE}/{created['id']}", json={"name": "Other"})

    assert response.status_code == 422


def test_change_status_of_unknown_equipment_returns_404(client: TestClient) -> None:
    response = client.put(f"{BASE}/{uuid4()}/status", json={"status": "inactive"})

    assert response.status_code == 404


# --- No deletion (RN-010) ------------------------------------------------------


def test_delete_is_not_allowed(client: TestClient) -> None:
    created = create(client)

    assert client.delete(f"{BASE}/{created['id']}").status_code == 405


# --- OpenAPI ----------------------------------------------------------------------


def test_openapi_documents_equipment_endpoints(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert set(paths[BASE]) == {"get", "post"}
    assert set(paths[f"{BASE}/{{equipment_id}}"]) == {"get", "patch"}
    assert set(paths[f"{BASE}/{{equipment_id}}/status"]) == {"put"}
