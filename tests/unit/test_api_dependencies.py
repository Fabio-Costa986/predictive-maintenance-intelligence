from collections.abc import Iterator

import pytest

from predictive_maintenance.adapters.api import dependencies
from predictive_maintenance.adapters.api.errors import STATUS_BY_ERROR
from predictive_maintenance.application.equipment.service import EquipmentService
from predictive_maintenance.domain.equipment.errors import EquipmentError
from predictive_maintenance.infrastructure.database.health import PostgresHealthCheck
from predictive_maintenance.infrastructure.database.unit_of_work import (
    SqlAlchemyUnitOfWork,
)


@pytest.fixture(autouse=True)
def fresh_session_factory() -> Iterator[None]:
    dependencies.get_session_factory.cache_clear()
    yield
    dependencies.dispose_session_factory()


def test_database_health_check_provider_returns_postgres_check() -> None:
    assert isinstance(dependencies.get_database_health_check(), PostgresHealthCheck)


def test_session_factory_is_created_once_without_connecting() -> None:
    assert dependencies.get_session_factory() is dependencies.get_session_factory()


def test_dispose_clears_the_cached_factory() -> None:
    first = dependencies.get_session_factory()

    dependencies.dispose_session_factory()

    assert dependencies.get_session_factory() is not first


def test_dispose_without_factory_is_a_no_op() -> None:
    dependencies.dispose_session_factory()

    assert dependencies.get_session_factory.cache_info().currsize == 0


def test_unit_of_work_factory_builds_sqlalchemy_units() -> None:
    factory = dependencies.get_unit_of_work_factory(dependencies.get_session_factory())

    assert isinstance(factory(), SqlAlchemyUnitOfWork)


def test_equipment_service_provider() -> None:
    service = dependencies.get_equipment_service(
        lambda: SqlAlchemyUnitOfWork(dependencies.get_session_factory())
    )

    assert isinstance(service, EquipmentService)


def test_unmapped_domain_error_falls_back_to_400() -> None:
    from fastapi.testclient import TestClient

    from predictive_maintenance.main import app

    class OddError(EquipmentError):
        pass

    @app.get("/__odd")
    def odd() -> None:
        raise OddError("odd")

    try:
        response = TestClient(app).get("/__odd")
    finally:
        app.router.routes.pop()

    assert OddError not in STATUS_BY_ERROR
    assert response.status_code == 400
    assert response.json() == {"detail": "odd"}
