"""EquipmentService use cases with in-memory doubles: no database involved."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from support.fakes import FakeUnitOfWork, InMemoryEquipmentRepository

from predictive_maintenance.application.equipment.service import (
    EquipmentService,
    RegisterEquipment,
    utc_now,
)
from predictive_maintenance.domain.equipment.entities import (
    Criticality,
    EquipmentStatus,
    EquipmentType,
)
from predictive_maintenance.domain.equipment.errors import (
    DuplicateEquipmentTagError,
    EquipmentNotFoundError,
    InvalidEquipmentError,
    InvalidStatusTransitionError,
)

T0 = datetime(2026, 12, 18, 9, 0, tzinfo=UTC)


class SteppingClock:
    """Each call returns a time one minute after the previous one."""

    def __init__(self) -> None:
        self.current = T0

    def __call__(self) -> datetime:
        moment = self.current
        self.current += timedelta(minutes=1)
        return moment


@pytest.fixture
def store() -> InMemoryEquipmentRepository:
    return InMemoryEquipmentRepository()


@pytest.fixture
def uow(store: InMemoryEquipmentRepository) -> FakeUnitOfWork:
    return FakeUnitOfWork(store)


@pytest.fixture
def service(uow: FakeUnitOfWork) -> EquipmentService:
    return EquipmentService(lambda: uow, clock=SteppingClock())


def motor(tag: str = "MTR-001") -> RegisterEquipment:
    return RegisterEquipment(
        tag=tag, name="Conveyor motor", equipment_type=EquipmentType.MOTOR
    )


def test_register_persists_and_commits(
    service: EquipmentService, uow: FakeUnitOfWork
) -> None:
    equipment = service.register(motor("mtr-001"))

    assert equipment.tag == "MTR-001"
    assert equipment.created_at == T0
    assert uow.commits == 1
    assert service.get(equipment.id) == equipment


def test_register_duplicate_tag_is_rejected_without_commit(
    service: EquipmentService, uow: FakeUnitOfWork
) -> None:
    service.register(motor("MTR-001"))

    with pytest.raises(DuplicateEquipmentTagError, match="MTR-001"):
        service.register(motor(" mtr-001 "))

    assert uow.commits == 1


def test_register_invalid_data_is_not_persisted(
    service: EquipmentService, store: InMemoryEquipmentRepository
) -> None:
    with pytest.raises(InvalidEquipmentError):
        service.register(motor("bad tag"))

    assert store.items == {}


def test_get_unknown_equipment_raises(service: EquipmentService) -> None:
    with pytest.raises(EquipmentNotFoundError):
        service.get(uuid4())


def test_list_all_filters_by_status(service: EquipmentService) -> None:
    first = service.register(motor("MTR-001"))
    service.register(motor("MTR-002"))
    service.change_status(first.id, EquipmentStatus.UNDER_MAINTENANCE)

    assert [e.tag for e in service.list_all()] == ["MTR-001", "MTR-002"]
    assert [e.tag for e in service.list_all(EquipmentStatus.ACTIVE)] == ["MTR-002"]


def test_update_details_persists_changes_with_clock_time(
    service: EquipmentService,
) -> None:
    equipment = service.register(motor())

    updated = service.update_details(
        equipment.id, {"criticality": Criticality.HIGH, "location": "Line 3"}
    )

    stored = service.get(equipment.id)
    assert stored.criticality is Criticality.HIGH
    assert stored.location == "Line 3"
    assert stored.updated_at == updated.updated_at == T0 + timedelta(minutes=1)


def test_invalid_update_is_not_committed(
    service: EquipmentService, uow: FakeUnitOfWork
) -> None:
    equipment = service.register(motor())

    with pytest.raises(InvalidEquipmentError):
        service.update_details(equipment.id, {"name": ""})

    assert uow.commits == 1
    assert service.get(equipment.id).name == "Conveyor motor"


def test_update_unknown_equipment_raises(service: EquipmentService) -> None:
    with pytest.raises(EquipmentNotFoundError):
        service.update_details(uuid4(), {"name": "x"})


def test_change_status_persists_new_status(service: EquipmentService) -> None:
    equipment = service.register(motor())

    service.change_status(equipment.id, EquipmentStatus.DECOMMISSIONED)

    assert service.get(equipment.id).status is EquipmentStatus.DECOMMISSIONED


def test_invalid_transition_is_not_committed(
    service: EquipmentService, uow: FakeUnitOfWork
) -> None:
    equipment = service.register(motor())
    service.change_status(equipment.id, EquipmentStatus.DECOMMISSIONED)

    with pytest.raises(InvalidStatusTransitionError):
        service.change_status(equipment.id, EquipmentStatus.ACTIVE)

    assert uow.commits == 2
    assert service.get(equipment.id).status is EquipmentStatus.DECOMMISSIONED


def test_change_status_of_unknown_equipment_raises(service: EquipmentService) -> None:
    with pytest.raises(EquipmentNotFoundError):
        service.change_status(uuid4(), EquipmentStatus.INACTIVE)


def test_default_clock_is_timezone_aware_utc() -> None:
    assert utc_now().tzinfo is UTC
