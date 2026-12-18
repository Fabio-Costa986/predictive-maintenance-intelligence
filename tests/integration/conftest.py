"""Fixtures for integration tests against a real PostgreSQL.

Tests use a dedicated database (``<PMI_DATABASE_NAME>_test`` by default, or
``PMI_TEST_DATABASE_NAME``) so migrations can be rolled back and forth without
touching development data. Each test runs inside a transaction that is rolled
back at the end.
"""

import os
from collections.abc import Iterator

import psycopg
import pytest
from psycopg import sql
from sqlalchemy import Connection, Engine
from sqlalchemy.orm import Session, sessionmaker

from predictive_maintenance.infrastructure.config import Settings
from predictive_maintenance.infrastructure.database import migrate
from predictive_maintenance.infrastructure.database.engine import (
    create_database_engine,
)


def _ensure_database_exists(settings: Settings) -> None:
    admin = settings.database_connection_kwargs()
    admin["dbname"] = "postgres"
    with psycopg.connect(**admin, autocommit=True) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (settings.database_name,),
        ).fetchone()
        if not exists:
            connection.execute(
                sql.SQL("CREATE DATABASE {}").format(
                    sql.Identifier(settings.database_name)
                )
            )


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    base = Settings()
    name = os.environ.get("PMI_TEST_DATABASE_NAME", f"{base.database_name}_test")
    settings = base.model_copy(update={"database_name": name})
    _ensure_database_exists(settings)
    return settings


@pytest.fixture(scope="session")
def migrated_engine(test_settings: Settings) -> Iterator[Engine]:
    migrate.upgrade(test_settings)
    engine = create_database_engine(test_settings)
    yield engine
    engine.dispose()


@pytest.fixture
def connection(migrated_engine: Engine) -> Iterator[Connection]:
    """A connection inside an outer transaction that is always rolled back."""
    connection = migrated_engine.connect()
    transaction = connection.begin()
    yield connection
    transaction.rollback()
    connection.close()


@pytest.fixture
def session_factory(connection: Connection) -> sessionmaker[Session]:
    """Sessions whose ``commit()`` only releases a savepoint of the outer
    transaction: code under test commits normally, yet nothing outlives the test."""
    return sessionmaker(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )


@pytest.fixture
def session(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    with session_factory() as session:
        yield session
