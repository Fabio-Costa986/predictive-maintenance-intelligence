"""Equipment entity and its value types."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from predictive_maintenance.domain.equipment.errors import (
    InvalidEquipmentError,
    InvalidStatusTransitionError,
)

TAG_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9-]{1,31}$")
TAG_MAX_LENGTH = 32
NAME_MAX_LENGTH = 120
LOCATION_MAX_LENGTH = 120


class EquipmentType(StrEnum):
    MOTOR = "motor"
    PUMP = "pump"
    COMPRESSOR = "compressor"
    FAN = "fan"
    GEARBOX = "gearbox"
    TURBINE = "turbine"
    OTHER = "other"


class Criticality(StrEnum):
    """Impact of a failure on the operation; drives alert priority."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EquipmentStatus(StrEnum):
    ACTIVE = "active"
    UNDER_MAINTENANCE = "under_maintenance"
    INACTIVE = "inactive"
    DECOMMISSIONED = "decommissioned"


_ALLOWED_TRANSITIONS: dict[EquipmentStatus, frozenset[EquipmentStatus]] = {
    EquipmentStatus.ACTIVE: frozenset(
        {
            EquipmentStatus.UNDER_MAINTENANCE,
            EquipmentStatus.INACTIVE,
            EquipmentStatus.DECOMMISSIONED,
        }
    ),
    EquipmentStatus.UNDER_MAINTENANCE: frozenset(
        {
            EquipmentStatus.ACTIVE,
            EquipmentStatus.INACTIVE,
            EquipmentStatus.DECOMMISSIONED,
        }
    ),
    EquipmentStatus.INACTIVE: frozenset(
        {
            EquipmentStatus.ACTIVE,
            EquipmentStatus.UNDER_MAINTENANCE,
            EquipmentStatus.DECOMMISSIONED,
        }
    ),
    EquipmentStatus.DECOMMISSIONED: frozenset(),
}


def normalize_tag(tag: str) -> str:
    """Asset tags are case-insensitive: ``" mtr-001 "`` becomes ``"MTR-001"``."""
    return tag.strip().upper()


def _utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass(eq=False)
class Equipment:
    """An industrial asset identified by a unique tag (e.g. ``MTR-001``)."""

    id: UUID
    tag: str
    name: str
    equipment_type: EquipmentType
    criticality: Criticality
    status: EquipmentStatus
    location: str | None
    installed_on: date | None
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        if not TAG_PATTERN.fullmatch(self.tag):
            raise InvalidEquipmentError(
                f"invalid tag {self.tag!r}: use 2-{TAG_MAX_LENGTH} uppercase "
                "letters, digits or hyphens, starting with a letter or digit"
            )
        if not self.name or len(self.name) > NAME_MAX_LENGTH:
            raise InvalidEquipmentError(
                f"name must have 1-{NAME_MAX_LENGTH} characters"
            )
        if self.location is not None and not (
            0 < len(self.location) <= LOCATION_MAX_LENGTH
        ):
            raise InvalidEquipmentError(
                f"location must have 1-{LOCATION_MAX_LENGTH} characters"
            )
        for moment in (self.created_at, self.updated_at):
            if moment.tzinfo is None:
                raise InvalidEquipmentError("timestamps must be timezone-aware")
        if self.updated_at < self.created_at:
            raise InvalidEquipmentError("updated_at cannot be earlier than created_at")

    @classmethod
    def register(
        cls,
        *,
        tag: str,
        name: str,
        equipment_type: EquipmentType,
        criticality: Criticality = Criticality.MEDIUM,
        location: str | None = None,
        installed_on: date | None = None,
        now: datetime | None = None,
    ) -> "Equipment":
        """Register a new equipment in service."""
        moment = now or _utcnow()
        if installed_on is not None and installed_on > moment.date():
            raise InvalidEquipmentError("installed_on cannot be in the future")
        cleaned_location = location.strip() if location else None
        return cls(
            id=uuid4(),
            tag=normalize_tag(tag),
            name=name.strip(),
            equipment_type=equipment_type,
            criticality=criticality,
            status=EquipmentStatus.ACTIVE,
            location=cleaned_location or None,
            installed_on=installed_on,
            created_at=moment,
            updated_at=moment,
        )

    @property
    def is_operational(self) -> bool:
        return self.status is EquipmentStatus.ACTIVE

    def change_status(
        self, new_status: EquipmentStatus, *, now: datetime | None = None
    ) -> None:
        """Move to ``new_status``. Decommissioning is final."""
        if new_status is self.status:
            return
        if new_status not in _ALLOWED_TRANSITIONS[self.status]:
            raise InvalidStatusTransitionError(self.status, new_status)
        self.status = new_status
        self.updated_at = now or _utcnow()

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Equipment) and other.id == self.id

    def __hash__(self) -> int:
        return hash(self.id)
