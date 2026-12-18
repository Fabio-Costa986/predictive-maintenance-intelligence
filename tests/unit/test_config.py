import pytest

from predictive_maintenance.infrastructure.config import Settings, get_settings


def test_settings_defaults() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.app_name == "predictive-maintenance"
    assert settings.app_version == "0.1.0"
    assert settings.environment == "development"


def test_settings_can_be_overridden_by_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PMI_ENVIRONMENT", "production")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.environment == "production"


def test_database_connection_kwargs_come_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PMI_DATABASE_HOST", "db.internal")
    monkeypatch.setenv("PMI_DATABASE_PORT", "6543")
    monkeypatch.setenv("PMI_DATABASE_PASSWORD", "s3cret")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.database_connection_kwargs() == {
        "host": "db.internal",
        "port": 6543,
        "dbname": "predictive_maintenance",
        "user": "pmi",
        "password": "s3cret",
        "connect_timeout": 3,
    }


def test_database_password_is_not_exposed_in_repr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PMI_DATABASE_PASSWORD", "s3cret")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert "s3cret" not in repr(settings)


def test_get_settings_is_cached() -> None:
    assert get_settings() is get_settings()
