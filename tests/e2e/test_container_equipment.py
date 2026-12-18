"""End-to-end: equipment API of the running stack (API container + PostgreSQL).

Deselected by default; run with ``pytest -m container`` while the stack is up.
Uses a random tag, so it can run against a database that already has data.
"""

import os
import secrets
from collections.abc import Iterator

import httpx
import pytest

pytestmark = pytest.mark.container

BASE_URL = os.environ.get("PMI_BASE_URL", "http://localhost:8000")
BASE = "/api/v1/equipment"


@pytest.fixture(scope="module")
def client() -> Iterator[httpx.Client]:
    with httpx.Client(base_url=BASE_URL, timeout=5.0) as http_client:
        yield http_client


def test_equipment_lifecycle_against_running_stack(client: httpx.Client) -> None:
    tag = f"E2E-{secrets.token_hex(4).upper()}"

    created = client.post(
        BASE,
        json={"tag": tag, "name": "E2E motor", "equipment_type": "motor"},
    )
    assert created.status_code == 201, created.text
    location = created.headers["Location"]

    assert client.get(location).json()["tag"] == tag
    assert tag in [e["tag"] for e in client.get(BASE).json()]

    duplicate = client.post(
        BASE, json={"tag": tag.lower(), "name": "Other", "equipment_type": "pump"}
    )
    assert duplicate.status_code == 409

    patched = client.patch(location, json={"criticality": "high"})
    assert patched.json()["criticality"] == "high"

    decommissioned = client.put(f"{location}/status", json={"status": "decommissioned"})
    assert decommissioned.json()["status"] == "decommissioned"
    assert (
        client.put(f"{location}/status", json={"status": "active"}).status_code == 409
    )
