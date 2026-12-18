"""Alembic migrations against a real PostgreSQL."""

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, inspect, text

from predictive_maintenance.infrastructure.config import Settings
from predictive_maintenance.infrastructure.database import migrate
from predictive_maintenance.infrastructure.database.base import Base

pytestmark = pytest.mark.integration


def test_upgrade_creates_equipment_table(migrated_engine: Engine) -> None:
    inspector = inspect(migrated_engine)

    assert {"equipment", "alembic_version"} <= set(inspector.get_table_names())
    assert {c["name"] for c in inspector.get_columns("equipment")} == {
        "id",
        "tag",
        "name",
        "equipment_type",
        "criticality",
        "status",
        "location",
        "installed_on",
        "created_at",
        "updated_at",
    }


def test_migration_history_is_linear() -> None:
    """A single head: parallel branches must be merged before release."""
    scripts = ScriptDirectory.from_config(migrate.alembic_config(Settings()))

    assert len(scripts.get_heads()) == 1


def test_database_is_at_latest_revision(
    test_settings: Settings, migrated_engine: Engine
) -> None:
    scripts = ScriptDirectory.from_config(migrate.alembic_config(test_settings))
    with migrated_engine.connect() as connection:
        version = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()

    assert version == scripts.get_current_head()


def test_orm_models_match_migrations(migrated_engine: Engine) -> None:
    """Fails when a model changes without a migration (run ``alembic revision``)."""
    with migrated_engine.connect() as connection:
        differences = compare_metadata(
            MigrationContext.configure(connection, opts={"compare_type": True}),
            Base.metadata,
        )

    assert differences == []


def test_downgrade_to_base_and_upgrade_again(
    test_settings: Settings, migrated_engine: Engine
) -> None:
    migrate.downgrade(test_settings, "base")
    assert "equipment" not in inspect(migrated_engine).get_table_names()

    migrate.upgrade(test_settings)
    assert "equipment" in inspect(migrated_engine).get_table_names()
