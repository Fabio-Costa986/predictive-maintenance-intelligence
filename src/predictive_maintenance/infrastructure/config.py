"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Every field can be overridden with a PMI_* variable."""

    model_config = SettingsConfigDict(
        env_prefix="PMI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "predictive-maintenance"
    app_title: str = "Predictive Maintenance Intelligence"
    app_description: str = "Industrial Predictive Maintenance Platform"
    app_version: str = "0.1.0"
    environment: str = "development"


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings."""
    return Settings()
