"""Apply Alembic migrations programmatically.

Used by the ``migrate`` service in compose.yaml and by the integration tests:

    python -m predictive_maintenance.infrastructure.database.migrate
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config

from predictive_maintenance.infrastructure.config import Settings, get_settings
from predictive_maintenance.infrastructure.database.engine import build_database_url

MIGRATIONS_DIR = Path(__file__).with_name("migrations")


def alembic_config(settings: Settings) -> Config:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    # Passed as an object, not through the ini parser, so the password is
    # neither interpolated nor rendered as text.
    config.attributes["database_url"] = build_database_url(settings)
    return config


def upgrade(settings: Settings, revision: str = "head") -> None:
    command.upgrade(alembic_config(settings), revision)


def downgrade(settings: Settings, revision: str) -> None:
    command.downgrade(alembic_config(settings), revision)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    upgrade(get_settings())


if __name__ == "__main__":
    main()
