"""SqlAlchemyEquipmentRepository against a real PostgreSQL."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from predictive_maintenance.domain.equipment.entities import (
    Criticality,
    Equipment,
    EquipmentStatus,
    EquipmentType,
)
from predictive_maintenance.domain.equipment.errors import (
    DuplicateEquipmentTagError,
    EquipmentNotFoundError,
)
from predictive_maintenance.domain.equipment.repository import EquipmentRepository
from predictive_maintenance.infrastructure.repositories.equipment import (
    SqlAlchemyEquipmentRepository,
)

pytestmark = pytest.mark.integration

NOW = datetime(2026, 12, 18, 9, 0, tzinfo=UTC)


def make_equipment(tag: str = "MTR-001", **overrides: object) -> Equipment:
    data: dict[str, object] = {
        "tag": tag,
        "name": f"Equipment {tag}",
        "equipment_type": EquipmentType.MOTOR,
        "criticality": Criticality.HIGH,
        "location": "Plant A / Line 2",
        "installed_on": date(2021, 3, 15),
        "now": NOW,
    }
    data.update(overrides)
    return Equipment.register(**data)  # type: ignore[arg-type]


@pytest.fixture
def repository(session: Session) -> EquipmentRepository:
    return SqlAlchemyEquipmentRepository(session)


def test_add_and_get_round_trip(
    repository: EquipmentRepository, session: Session
) -> None:
    equipment = make_equipment()

    repository.add(equipment)
    session.expunge_all()  # force a real read from the database
    loaded = repository.get(equipment.id)

    assert loaded is not None
    assert vars(loaded) == vars(equipment)


def test_timestamps_keep_timezone(
    repository: EquipmentRepository, session: Session
) -> None:
    equipment = make_equipment()
    repository.add(equipment)
    session.expunge_all()

    loaded = repository.get(equipment.id)

    assert loaded is not None
    assert loaded.created_at == NOW
    assert loaded.created_at.utcoffset() == timedelta(0)


def test_get_unknown_id_returns_none(repository: EquipmentRepository) -> None:
    assert repository.get(uuid4()) is None


def test_get_by_tag_is_case_insensitive(repository: EquipmentRepository) -> None:
    equipment = make_equipment("PMP-010", equipment_type=EquipmentType.PUMP)
    repository.add(equipment)

    assert repository.get_by_tag(" pmp-010 ") == equipment
    assert repository.get_by_tag("PMP-999") is None


def test_duplicate_tag_is_rejected_and_session_stays_usable(
    repository: EquipmentRepository,
) -> None:
    repository.add(make_equipment("MTR-001"))

    with pytest.raises(DuplicateEquipmentTagError) as error:
        repository.add(make_equipment("mtr-001"))

    assert error.value.tag == "MTR-001"
    repository.add(make_equipment("MTR-002"))
    assert [e.tag for e in repository.list_all()] == ["MTR-001", "MTR-002"]


def test_duplicate_id_is_not_reported_as_duplicate_tag(
    repository: EquipmentRepository,
) -> None:
    equipment = make_equipment("MTR-001")
    repository.add(equipment)
    clone = Equipment(**{**vars(equipment), "tag": "MTR-002"})

    with pytest.raises(IntegrityError):
        repository.add(clone)


def test_list_all_is_ordered_by_tag(repository: EquipmentRepository) -> None:
    for tag in ["FAN-003", "CMP-001", "MTR-002"]:
        repository.add(make_equipment(tag))

    assert [e.tag for e in repository.list_all()] == ["CMP-001", "FAN-003", "MTR-002"]


def test_update_persists_status_change(
    repository: EquipmentRepository, session: Session
) -> None:
    equipment = make_equipment()
    repository.add(equipment)
    later = NOW + timedelta(hours=2)
    equipment.change_status(EquipmentStatus.UNDER_MAINTENANCE, now=later)

    repository.update(equipment)
    session.expunge_all()
    loaded = repository.get(equipment.id)

    assert loaded is not None
    assert loaded.status is EquipmentStatus.UNDER_MAINTENANCE
    assert loaded.updated_at == later


def test_update_unknown_equipment_raises(repository: EquipmentRepository) -> None:
    with pytest.raises(EquipmentNotFoundError):
        repository.update(make_equipment())


def test_database_rejects_values_outside_the_enum(
    repository: EquipmentRepository, session: Session
) -> None:
    equipment = make_equipment()
    repository.add(equipment)

    with pytest.raises(IntegrityError, match="ck_equipment_status"):
        with session.begin_nested():
            session.execute(
                text("UPDATE equipment SET status = 'exploded' WHERE id = :id"),
                {"id": equipment.id},
            )


def test_list_all_filters_by_status_in_the_database(
    repository: EquipmentRepository,
) -> None:
    active = make_equipment("MTR-001")
    stopped = make_equipment("MTR-002")
    stopped.change_status(EquipmentStatus.INACTIVE, now=NOW)
    repository.add(active)
    repository.add(stopped)

    assert repository.list_all(EquipmentStatus.INACTIVE) == [stopped]
    assert repository.list_all(EquipmentStatus.ACTIVE) == [active]
    assert repository.list_all(EquipmentStatus.DECOMMISSIONED) == []
