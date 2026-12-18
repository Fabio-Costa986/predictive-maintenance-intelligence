"""Translate domain errors into HTTP responses."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from predictive_maintenance.domain.equipment.errors import (
    DuplicateEquipmentTagError,
    EquipmentError,
    EquipmentNotFoundError,
    InvalidEquipmentError,
    InvalidStatusTransitionError,
)

STATUS_BY_ERROR: dict[type[EquipmentError], int] = {
    EquipmentNotFoundError: status.HTTP_404_NOT_FOUND,
    DuplicateEquipmentTagError: status.HTTP_409_CONFLICT,
    InvalidStatusTransitionError: status.HTTP_409_CONFLICT,
    InvalidEquipmentError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


async def handle_equipment_error(request: Request, error: Exception) -> JSONResponse:
    status_code = next(
        (code for kind, code in STATUS_BY_ERROR.items() if isinstance(error, kind)),
        status.HTTP_400_BAD_REQUEST,
    )
    return JSONResponse(status_code=status_code, content={"detail": str(error)})


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(EquipmentError, handle_equipment_error)
