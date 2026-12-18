"""Alembic environment.

The database URL comes from ``config.attributes["database_url"]`` when migrations
run through ``migrate.py``, otherwise from the PMI_DATABASE_* settings (CLI).
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import URL, create_engine, pool

from predictive_maintenance.infrastructure.config import get_settings
from predictive_maintenance.infrastructure.database import models  # noqa: F401
from predictive_maintenance.infrastructure.database.base import Base
from predictive_maintenance.infrastructure.database.engine import build_database_url

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def database_url() -> URL:
    url = config.attributes.get("database_url")
    return url if isinstance(url, URL) else build_database_url(get_settings())


def run_migrations_offline() -> None:
    context.configure(
        url=database_url().render_as_string(hide_password=True),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
