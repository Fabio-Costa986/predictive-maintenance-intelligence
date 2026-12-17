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


def test_get_settings_is_cached() -> None:
    assert get_settings() is get_settings()
