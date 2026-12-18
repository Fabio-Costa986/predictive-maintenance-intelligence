"""ORM models. Importing this package registers every table in ``Base.metadata``."""

from predictive_maintenance.infrastructure.database.models.equipment import (
    EquipmentModel,
)

__all__ = ["EquipmentModel"]
