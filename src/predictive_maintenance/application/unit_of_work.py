"""Port: transaction boundary for a use case.

Usage::

    with uow_factory() as uow:
        uow.equipment.add(equipment)
        uow.commit()

Leaving the ``with`` block without ``commit()`` (or because of an exception)
rolls back every change made through the unit of work.
"""

from collections.abc import Callable
from types import TracebackType
from typing import Protocol, Self

from predictive_maintenance.domain.equipment.repository import EquipmentRepository


class UnitOfWork(Protocol):
    @property
    def equipment(self) -> EquipmentRepository: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


UnitOfWorkFactory = Callable[[], UnitOfWork]
