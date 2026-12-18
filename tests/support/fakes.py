"""In-memory test doubles for the persistence ports.

They honour the same contract as the SQLAlchemy implementations (see
tests/integration), including transactional behaviour: changes made through a
``FakeUnitOfWork`` are only visible to later units of work after ``commit()``.
"""

from copy import deepcopy
from types import TracebackType
from typing import Self
from uuid import UUID

from predictive_maintenance.domain.equipment.entities import (
    Equipment,
    EquipmentStatus,
    normalize_tag,
)
from predictive_maintenance.domain.equipment.errors import (
    DuplicateEquipmentTagError,
    EquipmentNotFoundError,
)


class InMemoryEquipmentRepository:
    def __init__(self, items: dict[UUID, Equipment] | None = None) -> None:
        self.items: dict[UUID, Equipment] = items if items is not None else {}

    def add(self, equipment: Equipment) -> None:
        if any(item.tag == equipment.tag for item in self.items.values()):
            raise DuplicateEquipmentTagError(equipment.tag)
        self.items[equipment.id] = deepcopy(equipment)

    def get(self, equipment_id: UUID) -> Equipment | None:
        return deepcopy(self.items.get(equipment_id))

    def get_by_tag(self, tag: str) -> Equipment | None:
        wanted = normalize_tag(tag)
        found = next((e for e in self.items.values() if e.tag == wanted), None)
        return deepcopy(found)

    def list_all(self, status: EquipmentStatus | None = None) -> list[Equipment]:
        selected = [e for e in self.items.values() if status in (None, e.status)]
        return deepcopy(sorted(selected, key=lambda e: e.tag))

    def update(self, equipment: Equipment) -> None:
        if equipment.id not in self.items:
            raise EquipmentNotFoundError(equipment.id)
        self.items[equipment.id] = deepcopy(equipment)


class FakeUnitOfWork:
    """Works on a copy of ``store``; ``commit()`` publishes the copy."""

    def __init__(self, store: InMemoryEquipmentRepository) -> None:
        self.store = store
        self.commits = 0
        self.equipment = InMemoryEquipmentRepository()

    def __enter__(self) -> Self:
        self.equipment = InMemoryEquipmentRepository(deepcopy(self.store.items))
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.rollback()

    def commit(self) -> None:
        self.store.items = deepcopy(self.equipment.items)
        self.commits += 1

    def rollback(self) -> None:
        self.equipment = InMemoryEquipmentRepository(deepcopy(self.store.items))
