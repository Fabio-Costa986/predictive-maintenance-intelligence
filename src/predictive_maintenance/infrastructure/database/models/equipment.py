"""Table mapping for the Equipment entity."""

import uuid
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Date, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from predictive_maintenance.domain.equipment.entities import (
    LOCATION_MAX_LENGTH,
    NAME_MAX_LENGTH,
    TAG_MAX_LENGTH,
    Criticality,
    EquipmentStatus,
    EquipmentType,
)
from predictive_maintenance.infrastructure.database.base import Base


def _string_enum(enum_class: type[StrEnum], name: str) -> Enum:
    """VARCHAR + CHECK constraint storing the enum *values* (e.g. ``"pump"``)."""
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        validate_strings=True,
        values_callable=lambda members: [member.value for member in members],
    )


class EquipmentModel(Base):
    __tablename__ = "equipment"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    tag: Mapped[str] = mapped_column(String(TAG_MAX_LENGTH), unique=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    equipment_type: Mapped[EquipmentType] = mapped_column(
        _string_enum(EquipmentType, "equipment_type")
    )
    criticality: Mapped[Criticality] = mapped_column(
        _string_enum(Criticality, "criticality")
    )
    status: Mapped[EquipmentStatus] = mapped_column(
        _string_enum(EquipmentStatus, "status"), index=True
    )
    location: Mapped[str | None] = mapped_column(String(LOCATION_MAX_LENGTH))
    installed_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
