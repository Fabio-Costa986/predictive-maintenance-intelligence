"""FastAPI dependency providers. Tests replace them via ``app.dependency_overrides``."""

from functools import lru_cache
from typing import Annotated, Protocol

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from predictive_maintenance.application.equipment.service import EquipmentService
from predictive_maintenance.application.unit_of_work import UnitOfWorkFactory
from predictive_maintenance.infrastructure.config import get_settings
from predictive_maintenance.infrastructure.database.engine import (
    create_database_engine,
    create_session_factory,
)
from predictive_maintenance.infrastructure.database.health import PostgresHealthCheck
from predictive_maintenance.infrastructure.database.unit_of_work import (
    SqlAlchemyUnitOfWork,
)


class HealthCheck(Protocol):
    def is_available(self) -> bool: ...


def get_database_health_check() -> HealthCheck:
    return PostgresHealthCheck(get_settings())


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """One engine (connection pool) per process, created on first use."""
    return create_session_factory(create_database_engine(get_settings()))


def dispose_session_factory() -> None:
    """Close pooled connections at shutdown, if the pool was ever created."""
    if get_session_factory.cache_info().currsize:
        engine = get_session_factory().kw["bind"]
        engine.dispose()
        get_session_factory.cache_clear()


def get_unit_of_work_factory(
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> UnitOfWorkFactory:
    return lambda: SqlAlchemyUnitOfWork(session_factory)


def get_equipment_service(
    uow_factory: Annotated[UnitOfWorkFactory, Depends(get_unit_of_work_factory)],
) -> EquipmentService:
    return EquipmentService(uow_factory)
