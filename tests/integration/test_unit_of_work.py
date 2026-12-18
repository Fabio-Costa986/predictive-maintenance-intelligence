"""Transaction semantics of SqlAlchemyUnitOfWork against PostgreSQL."""

from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session, sessionmaker

from predictive_maintenance.domain.equipment.entities import Equipment, EquipmentType
from predictive_maintenance.domain.equipment.errors import DuplicateEquipmentTagError
from predictive_maintenance.infrastructure.database.unit_of_work import (
    SqlAlchemyUnitOfWork,
)

pytestmark = pytest.mark.integration


def make(tag: str) -> Equipment:
    return Equipment.register(
        tag=tag,
        name=f"Equipment {tag}",
        equipment_type=EquipmentType.PUMP,
        now=datetime(2026, 12, 18, tzinfo=UTC),
    )


@pytest.fixture
def uow(session_factory: sessionmaker[Session]) -> SqlAlchemyUnitOfWork:
    return SqlAlchemyUnitOfWork(session_factory)


def stored_tags(session_factory: sessionmaker[Session]) -> list[str]:
    with SqlAlchemyUnitOfWork(session_factory) as uow:
        return [e.tag for e in uow.equipment.list_all()]


def test_committed_changes_are_visible_to_a_new_unit_of_work(
    uow: SqlAlchemyUnitOfWork, session_factory: sessionmaker[Session]
) -> None:
    with uow:
        uow.equipment.add(make("PMP-001"))
        uow.commit()

    assert stored_tags(session_factory) == ["PMP-001"]


def test_changes_without_commit_are_discarded(
    uow: SqlAlchemyUnitOfWork, session_factory: sessionmaker[Session]
) -> None:
    with uow:
        uow.equipment.add(make("PMP-001"))

    assert stored_tags(session_factory) == []


def test_exception_inside_the_unit_of_work_rolls_back(
    uow: SqlAlchemyUnitOfWork, session_factory: sessionmaker[Session]
) -> None:
    with pytest.raises(RuntimeError), uow:
        uow.equipment.add(make("PMP-001"))
        raise RuntimeError("use case failed after writing")

    assert stored_tags(session_factory) == []


def test_explicit_rollback_discards_pending_changes(
    uow: SqlAlchemyUnitOfWork, session_factory: sessionmaker[Session]
) -> None:
    with uow:
        uow.equipment.add(make("PMP-001"))
        uow.rollback()
        uow.equipment.add(make("PMP-002"))
        uow.commit()

    assert stored_tags(session_factory) == ["PMP-002"]


def test_duplicate_does_not_spoil_the_rest_of_the_transaction(
    uow: SqlAlchemyUnitOfWork, session_factory: sessionmaker[Session]
) -> None:
    with uow:
        uow.equipment.add(make("PMP-001"))
        with pytest.raises(DuplicateEquipmentTagError):
            uow.equipment.add(make("PMP-001"))
        uow.equipment.add(make("PMP-002"))
        uow.commit()

    assert stored_tags(session_factory) == ["PMP-001", "PMP-002"]
