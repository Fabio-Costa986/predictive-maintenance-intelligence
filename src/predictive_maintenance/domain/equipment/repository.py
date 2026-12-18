"""Port: persistence contract for equipment, implemented by the infrastructure."""

from typing import Protocol
from uuid import UUID

from predictive_maintenance.domain.equipment.entities import Equipment, EquipmentStatus


class EquipmentRepository(Protocol):
    def add(self, equipment: Equipment) -> None:
        """Store a new equipment. Raises ``DuplicateEquipmentTagError``."""
        ...

    def get(self, equipment_id: UUID) -> Equipment | None: ...

    def get_by_tag(self, tag: str) -> Equipment | None:
        """Find by tag, case-insensitively."""
        ...

    def list_all(self, status: EquipmentStatus | None = None) -> list[Equipment]:
        """All equipment ordered by tag, optionally only those in ``status``."""
        ...

    def update(self, equipment: Equipment) -> None:
        """Persist changes. Raises ``EquipmentNotFoundError``."""
        ...
