"""Equipment Management endpoints (RF-001).

There is no DELETE: equipment is decommissioned instead, preserving its
history (RN-010).
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from predictive_maintenance.adapters.api.dependencies import get_equipment_service
from predictive_maintenance.adapters.api.schemas.equipment import (
    EquipmentCreate,
    EquipmentResponse,
    EquipmentUpdate,
    StatusChange,
)
from predictive_maintenance.application.equipment.service import (
    EquipmentService,
    RegisterEquipment,
)
from predictive_maintenance.domain.equipment.entities import EquipmentStatus

router = APIRouter(prefix="/api/v1/equipment", tags=["Equipment"])

Service = Annotated[EquipmentService, Depends(get_equipment_service)]

ERROR_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_404_NOT_FOUND: {"description": "Equipment not found"},
    status.HTTP_409_CONFLICT: {"description": "Conflict with the current state"},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid data"},
}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {"description": "Tag already registered"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid data"},
    },
)
def register_equipment(
    body: EquipmentCreate, service: Service, response: Response
) -> EquipmentResponse:
    equipment = service.register(RegisterEquipment(**body.model_dump()))
    response.headers["Location"] = f"{router.prefix}/{equipment.id}"
    return EquipmentResponse.model_validate(equipment)


@router.get("")
def list_equipment(
    service: Service, status: EquipmentStatus | None = None
) -> list[EquipmentResponse]:
    return [EquipmentResponse.model_validate(e) for e in service.list_all(status)]


@router.get("/{equipment_id}", responses=ERROR_RESPONSES)
def get_equipment(equipment_id: UUID, service: Service) -> EquipmentResponse:
    return EquipmentResponse.model_validate(service.get(equipment_id))


@router.patch("/{equipment_id}", responses=ERROR_RESPONSES)
def update_equipment(
    equipment_id: UUID, body: EquipmentUpdate, service: Service
) -> EquipmentResponse:
    equipment = service.update_details(equipment_id, body.to_changes())
    return EquipmentResponse.model_validate(equipment)


@router.put("/{equipment_id}/status", responses=ERROR_RESPONSES)
def change_equipment_status(
    equipment_id: UUID, body: StatusChange, service: Service
) -> EquipmentResponse:
    equipment = service.change_status(equipment_id, body.status)
    return EquipmentResponse.model_validate(equipment)
