"""Errors raised by the Equipment Management domain."""

from uuid import UUID


class EquipmentError(Exception):
    """Base class for equipment domain errors."""


class InvalidEquipmentError(EquipmentError, ValueError):
    """Equipment data violates a business rule."""


class InvalidStatusTransitionError(EquipmentError):
    """The requested status change is not allowed."""

    def __init__(self, current: str, requested: str) -> None:
        super().__init__(
            f"cannot change equipment status from {current} to {requested}"
        )
        self.current = current
        self.requested = requested


class EquipmentNotFoundError(EquipmentError):
    def __init__(self, equipment_id: UUID) -> None:
        super().__init__(f"equipment {equipment_id} not found")
        self.equipment_id = equipment_id


class DuplicateEquipmentTagError(EquipmentError):
    def __init__(self, tag: str) -> None:
        super().__init__(f"equipment tag {tag} is already registered")
        self.tag = tag
