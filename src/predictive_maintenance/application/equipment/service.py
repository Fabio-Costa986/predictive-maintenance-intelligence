"""Equipment Management use cases (RF-001).

Each public method is one use case and one transaction.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID

from predictive_maintenance.application.unit_of_work import UnitOfWorkFactory
from predictive_maintenance.domain.equipment.entities import (
    Criticality,
    Equipment,
    EquipmentDetails,
    EquipmentStatus,
    EquipmentType,
    normalize_tag,
)
from predictive_maintenance.domain.equipment.errors import (
    DuplicateEquipmentTagError,
    EquipmentNotFoundError,
)

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class RegisterEquipment:
    tag: str
    name: str
    equipment_type: EquipmentType
    criticality: Criticality = Criticality.MEDIUM
    location: str | None = None
    installed_on: date | None = None


class EquipmentService:
    def __init__(self, uow_factory: UnitOfWorkFactory, clock: Clock = utc_now) -> None:
        self._uow_factory = uow_factory
        self._clock = clock

    def register(self, command: RegisterEquipment) -> Equipment:
        """Register a new equipment. The tag must be unique (RN-001)."""
        with self._uow_factory() as uow:
            if uow.equipment.get_by_tag(command.tag) is not None:
                raise DuplicateEquipmentTagError(normalize_tag(command.tag))
            equipment = Equipment.register(
                tag=command.tag,
                name=command.name,
                equipment_type=command.equipment_type,
                criticality=command.criticality,
                location=command.location,
                installed_on=command.installed_on,
                now=self._clock(),
            )
            # The repository still enforces uniqueness for concurrent requests.
            uow.equipment.add(equipment)
            uow.commit()
            return equipment

    def get(self, equipment_id: UUID) -> Equipment:
        with self._uow_factory() as uow:
            return _require(uow.equipment.get(equipment_id), equipment_id)

    def list_all(self, status: EquipmentStatus | None = None) -> list[Equipment]:
        with self._uow_factory() as uow:
            return uow.equipment.list_all(status)

    def update_details(
        self, equipment_id: UUID, changes: EquipmentDetails
    ) -> Equipment:
        with self._uow_factory() as uow:
            equipment = _require(uow.equipment.get(equipment_id), equipment_id)
            equipment.update_details(changes, now=self._clock())
            uow.equipment.update(equipment)
            uow.commit()
            return equipment

    def change_status(self, equipment_id: UUID, status: EquipmentStatus) -> Equipment:
        with self._uow_factory() as uow:
            equipment = _require(uow.equipment.get(equipment_id), equipment_id)
            equipment.change_status(status, now=self._clock())
            uow.equipment.update(equipment)
            uow.commit()
            return equipment


def _require(equipment: Equipment | None, equipment_id: UUID) -> Equipment:
    if equipment is None:
        raise EquipmentNotFoundError(equipment_id)
    return equipment
