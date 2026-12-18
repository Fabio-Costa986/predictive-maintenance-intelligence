"""Database wiring that can be checked without a running PostgreSQL."""

import pytest
from pydantic import SecretStr

from predictive_maintenance.infrastructure.config import Settings
from predictive_maintenance.infrastructure.database import migrate
from predictive_maintenance.infrastructure.database.base import Base
from predictive_maintenance.infrastructure.database.engine import (
    build_database_url,
    create_database_engine,
    create_session_factory,
)


def make_settings() -> Settings:
    return Settings(  # type: ignore[call-arg]
        _env_file=None,
        database_host="db.test",
        database_port=6543,
        database_user="pmi",
        database_password=SecretStr("p@ss:w/rd"),
        database_name="pm",
    )


def test_database_url_uses_psycopg_driver_and_escapes_password() -> None:
    url = build_database_url(make_settings())

    assert url.drivername == "postgresql+psycopg"
    assert (url.host, url.port, url.database) == ("db.test", 6543, "pm")
    assert url.password == "p@ss:w/rd"
    assert "p@ss" not in str(url)


def test_engine_and_session_factory_are_bound_without_connecting() -> None:
    engine = create_database_engine(make_settings())
    factory = create_session_factory(engine)

    assert engine.url.host == "db.test"
    assert factory.kw["bind"] is engine
    assert factory.kw["expire_on_commit"] is False
    engine.dispose()


def test_metadata_registers_equipment_table() -> None:
    import predictive_maintenance.infrastructure.database.models  # noqa: F401

    assert "equipment" in Base.metadata.tables


def test_alembic_config_points_to_packaged_migrations() -> None:
    config = migrate.alembic_config(make_settings())

    script_location = config.get_main_option("script_location")
    assert script_location is not None
    assert script_location.endswith("migrations")
    assert (migrate.MIGRATIONS_DIR / "env.py").is_file()
    assert any((migrate.MIGRATIONS_DIR / "versions").glob("*_0001_*.py"))
    assert config.attributes["database_url"].host == "db.test"


def test_main_upgrades_to_head(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(migrate, "upgrade", lambda settings: calls.append("head"))

    migrate.main()

    assert calls == ["head"]
