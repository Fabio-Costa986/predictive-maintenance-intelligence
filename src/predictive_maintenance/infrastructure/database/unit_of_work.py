"""SQLAlchemy implementation of the ``UnitOfWork`` port: one session per use case."""

from types import TracebackType
from typing import Self

from sqlalchemy.orm import Session, sessionmaker

from predictive_maintenance.infrastructure.repositories.equipment import (
    SqlAlchemyEquipmentRepository,
)


class SqlAlchemyUnitOfWork:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def __enter__(self) -> Self:
        self._session = self._session_factory()
        self.equipment = SqlAlchemyEquipmentRepository(self._session)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        # Anything not committed is discarded; after commit() this is a no-op.
        self.rollback()
        self._session.close()

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()
