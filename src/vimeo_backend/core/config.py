from functools import lru_cache
from typing import Literal
from uuid import UUID

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    database_url: str
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    video_provider: Literal["mux"] = "mux"
    video_upload_cors_origin: str = "*"
    mux_token_id: str | None = None
    mux_token_secret: str | None = None
    mux_test_mode: bool = False
    mux_webhook_secret: SecretStr | None = None
    supabase_url: str = Field(pattern=r"^https://[^/\s]+$")
    admin_user_id: UUID
    admin_require_mfa: bool = True

    @property
    def async_database_url(self) -> str:
        """Return DATABASE_URL using the asyncpg driver required by SQLAlchemy."""
        for prefix in ("postgresql://", "postgres://"):
            if self.database_url.startswith(prefix):
                return "postgresql+asyncpg://" + self.database_url.removeprefix(prefix)
        return self.database_url

    @property
    def supabase_auth_url(self) -> str:
        """Return the Supabase Auth base URL, which is also the `iss` claim of its access tokens."""
        return f"{self.supabase_url}/auth/v1"

    @property
    def supabase_jwks_url(self) -> str:
        """Return the URL of the public keys that verify Supabase Auth access tokens."""
        return f"{self.supabase_auth_url}/.well-known/jwks.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
