from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from predictive_maintenance.domain.equipment.entities import (
    Criticality,
    Equipment,
    EquipmentStatus,
    EquipmentType,
    normalize_tag,
)
from predictive_maintenance.domain.equipment.errors import (
    InvalidEquipmentError,
    InvalidStatusTransitionError,
)

NOW = datetime(2026, 12, 18, 9, 0, tzinfo=UTC)


def register(**overrides: object) -> Equipment:
    data: dict[str, object] = {
        "tag": "MTR-001",
        "name": "Main conveyor motor",
        "equipment_type": EquipmentType.MOTOR,
        "now": NOW,
    }
    data.update(overrides)
    return Equipment.register(**data)  # type: ignore[arg-type]


# --- Registration -----------------------------------------------------------


def test_register_creates_active_equipment_with_defaults() -> None:
    equipment = register()

    assert equipment.status is EquipmentStatus.ACTIVE
    assert equipment.criticality is Criticality.MEDIUM
    assert equipment.location is None
    assert equipment.created_at == equipment.updated_at == NOW
    assert equipment.is_operational


def test_register_normalizes_tag_name_and_location() -> None:
    equipment = register(tag="  mtr-001 ", name="  Motor  ", location="  Line 2 ")

    assert equipment.tag == "MTR-001"
    assert equipment.name == "Motor"
    assert equipment.location == "Line 2"


def test_register_turns_blank_location_into_none() -> None:
    assert register(location="   ").location is None


def test_register_assigns_unique_ids() -> None:
    assert register().id != register().id


def test_register_uses_current_utc_time_by_default() -> None:
    before = datetime.now(UTC)
    equipment = Equipment.register(
        tag="PMP-001", name="Pump", equipment_type=EquipmentType.PUMP
    )
    assert before <= equipment.created_at <= datetime.now(UTC)


@pytest.mark.parametrize(
    "tag",
    ["", "A", "MTR 001", "-MTR", "MTR_001", "M" * 33, "MTR/1"],
)
def test_register_rejects_invalid_tags(tag: str) -> None:
    with pytest.raises(InvalidEquipmentError, match="invalid tag"):
        register(tag=tag)


@pytest.mark.parametrize("name", ["", "   ", "x" * 121])
def test_register_rejects_invalid_names(name: str) -> None:
    with pytest.raises(InvalidEquipmentError, match="name"):
        register(name=name)


def test_register_rejects_too_long_location() -> None:
    with pytest.raises(InvalidEquipmentError, match="location"):
        register(location="x" * 121)


def test_register_accepts_installation_today() -> None:
    assert register(installed_on=NOW.date()).installed_on == NOW.date()


def test_register_rejects_installation_in_the_future() -> None:
    with pytest.raises(InvalidEquipmentError, match="future"):
        register(installed_on=NOW.date() + timedelta(days=1))


def test_normalize_tag() -> None:
    assert normalize_tag(" cmp-07 ") == "CMP-07"


# --- Invariants on reconstruction -------------------------------------------


def test_rejects_naive_timestamps() -> None:
    naive = NOW.replace(tzinfo=None)
    with pytest.raises(InvalidEquipmentError, match="timezone-aware"):
        replace(register(), created_at=naive, updated_at=naive)


def test_rejects_updated_before_created() -> None:
    with pytest.raises(InvalidEquipmentError, match="earlier"):
        replace(register(), updated_at=NOW - timedelta(seconds=1))


def test_rejects_empty_location_on_reconstruction() -> None:
    with pytest.raises(InvalidEquipmentError, match="location"):
        replace(register(), location="")


# --- Status lifecycle ---------------------------------------------------------


def test_start_maintenance_updates_status_and_timestamp() -> None:
    equipment = register()
    later = NOW + timedelta(hours=1)

    equipment.change_status(EquipmentStatus.UNDER_MAINTENANCE, now=later)

    assert equipment.status is EquipmentStatus.UNDER_MAINTENANCE
    assert equipment.updated_at == later
    assert not equipment.is_operational


def test_return_to_service_after_maintenance() -> None:
    equipment = register()
    equipment.change_status(EquipmentStatus.UNDER_MAINTENANCE, now=NOW)

    equipment.change_status(EquipmentStatus.ACTIVE, now=NOW)

    assert equipment.is_operational


def test_change_to_same_status_is_a_no_op() -> None:
    equipment = register()

    equipment.change_status(EquipmentStatus.ACTIVE, now=NOW + timedelta(days=1))

    assert equipment.updated_at == NOW


@pytest.mark.parametrize(
    "target",
    [
        EquipmentStatus.ACTIVE,
        EquipmentStatus.UNDER_MAINTENANCE,
        EquipmentStatus.INACTIVE,
    ],
)
def test_decommissioning_is_final(target: EquipmentStatus) -> None:
    equipment = register()
    equipment.change_status(EquipmentStatus.DECOMMISSIONED, now=NOW)

    with pytest.raises(InvalidStatusTransitionError) as error:
        equipment.change_status(target, now=NOW)

    assert error.value.current == EquipmentStatus.DECOMMISSIONED
    assert error.value.requested == target


def test_change_status_uses_current_time_by_default() -> None:
    equipment = register()

    equipment.change_status(EquipmentStatus.INACTIVE)

    assert equipment.updated_at > NOW


# --- Identity -----------------------------------------------------------------


def test_equality_and_hash_are_based_on_identity() -> None:
    equipment = register()
    renamed = replace(equipment, name="Renamed")

    assert equipment == renamed
    assert hash(equipment) == hash(renamed)
    assert equipment != register()
    assert equipment != "MTR-001"


def test_installation_date_type() -> None:
    assert isinstance(register(installed_on=date(2020, 1, 1)).installed_on, date)
