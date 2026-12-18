"""HTTP → use case → PostgreSQL, through the real dependency wiring.

Only the session factory is replaced, by one bound to the test transaction, so
routing, validation, services, unit of work, repository, ORM and constraints are
all exercised for real.
"""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, text
from sqlalchemy.orm import Session, sessionmaker

from predictive_maintenance.adapters.api.dependencies import get_session_factory
from predictive_maintenance.main import app

pytestmark = pytest.mark.integration

BASE = "/api/v1/equipment"


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    yield TestClient(app)
    app.dependency_overrides.clear()


def payload(tag: str = "MTR-001", **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "tag": tag,
        "name": f"Equipment {tag}",
        "equipment_type": "motor",
        "criticality": "high",
        "location": "Plant A / Line 2",
        "installed_on": "2021-03-15",
    }
    body.update(overrides)
    return body


def row(connection: Connection, tag: str) -> dict[str, Any] | None:
    result = connection.execute(
        text("SELECT * FROM equipment WHERE tag = :tag"), {"tag": tag}
    ).mappings()
    found = result.one_or_none()
    return dict(found) if found else None


def count(connection: Connection) -> int:
    return int(connection.execute(text("SELECT count(*) FROM equipment")).scalar_one())


def test_registered_equipment_is_stored_in_postgres(
    client: TestClient, connection: Connection
) -> None:
    response = client.post(BASE, json=payload("mtr-001"))

    assert response.status_code == 201
    stored = row(connection, "MTR-001")
    assert stored is not None
    assert str(stored["id"]) == response.json()["id"]
    assert stored["status"] == "active"
    assert stored["criticality"] == "high"
    assert stored["created_at"].tzinfo is not None


def test_full_lifecycle_over_http(client: TestClient, connection: Connection) -> None:
    created = client.post(BASE, json=payload()).json()
    url = f"{BASE}/{created['id']}"

    assert client.get(url).json() == created
    client.patch(url, json={"criticality": "low", "location": None})
    client.put(f"{url}/status", json={"status": "under_maintenance"})
    fetched = client.get(url).json()

    assert fetched["criticality"] == "low"
    assert fetched["location"] is None
    assert fetched["status"] == "under_maintenance"
    assert fetched["updated_at"] > created["updated_at"]
    stored = row(connection, "MTR-001")
    assert stored is not None
    assert (stored["criticality"], stored["location"], stored["status"]) == (
        "low",
        None,
        "under_maintenance",
    )


def test_list_reads_from_the_database(
    client: TestClient, connection: Connection
) -> None:
    for tag in ["PMP-002", "CMP-001"]:
        client.post(BASE, json=payload(tag))

    assert [e["tag"] for e in client.get(BASE).json()] == ["CMP-001", "PMP-002"]
    assert count(connection) == 2


def test_duplicate_tag_returns_409_and_stores_nothing_new(
    client: TestClient, connection: Connection
) -> None:
    client.post(BASE, json=payload("MTR-001"))

    response = client.post(BASE, json=payload("mtr-001", name="Another"))

    assert response.status_code == 409
    assert count(connection) == 1
    stored = row(connection, "MTR-001")
    assert stored is not None
    assert stored["name"] == "Equipment MTR-001"


def test_rejected_registration_leaves_no_row(
    client: TestClient, connection: Connection
) -> None:
    response = client.post(BASE, json=payload("bad tag"))

    assert response.status_code == 422
    assert count(connection) == 0


def test_rejected_update_leaves_row_unchanged(
    client: TestClient, connection: Connection
) -> None:
    created = client.post(BASE, json=payload()).json()
    before = row(connection, "MTR-001")

    response = client.patch(
        f"{BASE}/{created['id']}", json={"criticality": "low", "name": "x" * 121}
    )

    assert response.status_code == 422
    assert row(connection, "MTR-001") == before


def test_rejected_transition_leaves_status_unchanged(
    client: TestClient, connection: Connection
) -> None:
    created = client.post(BASE, json=payload()).json()
    url = f"{BASE}/{created['id']}/status"
    client.put(url, json={"status": "decommissioned"})

    response = client.put(url, json={"status": "active"})

    assert response.status_code == 409
    stored = row(connection, "MTR-001")
    assert stored is not None
    assert stored["status"] == "decommissioned"


def test_data_written_outside_the_api_is_served(
    client: TestClient, connection: Connection
) -> None:
    """The API reads what is in the database, not a cached copy."""
    created = client.post(BASE, json=payload()).json()
    connection.execute(
        text("UPDATE equipment SET name = 'Renamed in SQL' WHERE tag = 'MTR-001'")
    )

    assert client.get(f"{BASE}/{created['id']}").json()["name"] == "Renamed in SQL"
