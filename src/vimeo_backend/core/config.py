from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    video_provider: Literal["mux"] = "mux"
    video_upload_cors_origin: str = "*"
    mux_token_id: str | None = None
    mux_token_secret: str | None = None
    mux_test_mode: bool = False

    @property
    def async_database_url(self) -> str:
        """Return DATABASE_URL using the asyncpg driver required by SQLAlchemy."""
        for prefix in ("postgresql://", "postgres://"):
            if self.database_url.startswith(prefix):
                return "postgresql+asyncpg://" + self.database_url.removeprefix(prefix)
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
