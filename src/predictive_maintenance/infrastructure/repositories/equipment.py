"""SQLAlchemy implementation of the ``EquipmentRepository`` port.

The repository does not commit: the caller owns the transaction (session).
"""

from uuid import UUID

from psycopg.errors import UniqueViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from predictive_maintenance.domain.equipment.entities import (
    Equipment,
    EquipmentStatus,
    normalize_tag,
)
from predictive_maintenance.domain.equipment.errors import (
    DuplicateEquipmentTagError,
    EquipmentNotFoundError,
)
from predictive_maintenance.infrastructure.database.models import EquipmentModel

TAG_UNIQUE_CONSTRAINT = "uq_equipment_tag"


class SqlAlchemyEquipmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, equipment: Equipment) -> None:
        try:
            # Savepoint: a duplicate tag must not invalidate the caller's transaction.
            with self._session.begin_nested():
                self._session.add(_to_model(equipment))
        except IntegrityError as error:
            if _violates(error, TAG_UNIQUE_CONSTRAINT):
                raise DuplicateEquipmentTagError(equipment.tag) from error
            raise

    def get(self, equipment_id: UUID) -> Equipment | None:
        model = self._session.get(EquipmentModel, equipment_id)
        return _to_entity(model) if model else None

    def get_by_tag(self, tag: str) -> Equipment | None:
        statement = select(EquipmentModel).where(
            EquipmentModel.tag == normalize_tag(tag)
        )
        model = self._session.scalars(statement).one_or_none()
        return _to_entity(model) if model else None

    def list_all(self, status: EquipmentStatus | None = None) -> list[Equipment]:
        statement = select(EquipmentModel).order_by(EquipmentModel.tag)
        if status is not None:
            statement = statement.where(EquipmentModel.status == status)
        return [_to_entity(model) for model in self._session.scalars(statement)]

    def update(self, equipment: Equipment) -> None:
        model = self._session.get(EquipmentModel, equipment.id)
        if model is None:
            raise EquipmentNotFoundError(equipment.id)
        model.name = equipment.name
        model.equipment_type = equipment.equipment_type
        model.criticality = equipment.criticality
        model.status = equipment.status
        model.location = equipment.location
        model.installed_on = equipment.installed_on
        model.updated_at = equipment.updated_at
        self._session.flush()


def _violates(error: IntegrityError, constraint: str) -> bool:
    return (
        isinstance(error.orig, UniqueViolation)
        and error.orig.diag.constraint_name == constraint
    )


def _to_model(equipment: Equipment) -> EquipmentModel:
    return EquipmentModel(
        id=equipment.id,
        tag=equipment.tag,
        name=equipment.name,
        equipment_type=equipment.equipment_type,
        criticality=equipment.criticality,
        status=equipment.status,
        location=equipment.location,
        installed_on=equipment.installed_on,
        created_at=equipment.created_at,
        updated_at=equipment.updated_at,
    )


def _to_entity(model: EquipmentModel) -> Equipment:
    return Equipment(
        id=model.id,
        tag=model.tag,
        name=model.name,
        equipment_type=model.equipment_type,
        criticality=model.criticality,
        status=model.status,
        location=model.location,
        installed_on=model.installed_on,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )
