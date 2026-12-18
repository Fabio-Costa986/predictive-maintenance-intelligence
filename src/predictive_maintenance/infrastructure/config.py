"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import TypedDict

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConnectionKwargs(TypedDict):
    host: str
    port: int
    dbname: str
    user: str
    password: str
    connect_timeout: int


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

    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "predictive_maintenance"
    database_user: str = "pmi"
    database_password: SecretStr = SecretStr("")
    database_connect_timeout: int = 3

    def database_connection_kwargs(self) -> DatabaseConnectionKwargs:
        """Keyword arguments for ``psycopg.connect``."""
        return {
            "host": self.database_host,
            "port": self.database_port,
            "dbname": self.database_name,
            "user": self.database_user,
            "password": self.database_password.get_secret_value(),
            "connect_timeout": self.database_connect_timeout,
        }


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings."""
    return Settings()
