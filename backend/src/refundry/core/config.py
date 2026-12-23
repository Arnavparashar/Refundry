"""Settings, read from the environment first and then from the .env file in the project root."""

from pathlib import Path
from typing import Annotated

from pydantic import BeforeValidator, Field, SecretStr
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy import URL

ENV_FILE = Path(__file__).resolve().parents[4] / ".env"


def _split_origins(value: object) -> object:
    if isinstance(value, str):
        return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]
    return value


class _DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )

    db_host: str = "127.0.0.1"
    db_port: int = 5440
    db_name: str = "refundry"

    def _url(self, user: str, password: SecretStr) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=user,
            password=password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


class Settings(_DatabaseSettings):
    """What the API needs. The owner password is deliberately absent."""

    db_app_user: str = "refundry_app"
    db_app_password: SecretStr = Field(min_length=1)
    # Neon refuses a hashed password. Turn this off only over a verified TLS connection.
    db_hash_app_password: bool = True
    allowed_origins: Annotated[frozenset[str], NoDecode, BeforeValidator(_split_origins)] = (
        frozenset({"http://localhost:5173"})
    )
    cookie_secure: bool = True
    # Lets anyone in without a password. Only for a public demo on simulated data.
    demo_access: bool = False
    # Shared with the web server when the API can be reached without it. See core/proxy.py.
    proxy_key: SecretStr | None = Field(default=None, min_length=20)
    visitor_requests_per_minute: int = 300
    visitor_changes_per_minute: int = 30

    @property
    def database_url(self) -> URL:
        return self._url(self.db_app_user, self.db_app_password)


class OwnerSettings(_DatabaseSettings):
    """For `refundry.manage` only."""

    db_owner_user: str = "refundry_owner"
    db_owner_password: SecretStr = Field(min_length=1)

    @property
    def database_url(self) -> URL:
        return self._url(self.db_owner_user, self.db_owner_password)


class DemoSettings(BaseSettings):
    """For `refundry.manage seed` and `reset` only."""

    model_config = _DatabaseSettings.model_config

    demo_access: bool = False
    demo_staff_password: SecretStr = SecretStr("")
    demo_approver_password: SecretStr = SecretStr("")
