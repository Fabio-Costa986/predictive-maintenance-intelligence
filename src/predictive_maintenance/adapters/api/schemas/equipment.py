"""Equipment API schemas.

Pydantic checks types and enums; business rules (tag format, lengths, dates)
stay in the domain, so they are enforced the same way for every entry point.
"""

from datetime import date, datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from predictive_maintenance.domain.equipment.entities import (
    Criticality,
    EquipmentDetails,
    EquipmentStatus,
    EquipmentType,
)


class EquipmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tag: str = Field(examples=["MTR-001"])
    name: str = Field(examples=["Main conveyor motor"])
    equipment_type: EquipmentType
    criticality: Criticality = Criticality.MEDIUM
    location: str | None = Field(default=None, examples=["Plant A / Line 2"])
    installed_on: date | None = None


class EquipmentUpdate(BaseModel):
    """Partial update: only fields present in the body change; ``null`` clears
    ``location`` and ``installed_on``."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    criticality: Criticality | None = None
    location: str | None = None
    installed_on: date | None = None

    @model_validator(mode="after")
    def required_fields_are_not_null(self) -> Self:
        for field in ("name", "criticality"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self

    def to_changes(self) -> EquipmentDetails:
        changes = EquipmentDetails()
        if self.name is not None:
            changes["name"] = self.name
        if self.criticality is not None:
            changes["criticality"] = self.criticality
        if "location" in self.model_fields_set:
            changes["location"] = self.location
        if "installed_on" in self.model_fields_set:
            changes["installed_on"] = self.installed_on
        return changes


class StatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: EquipmentStatus


class EquipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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
