import pytest
from pydantic import ValidationError

from vimeo_backend.core.config import Settings


def test_async_database_url_uses_asyncpg_driver() -> None:
    settings = Settings(database_url="postgresql://user:pass@host:5432/db")

    assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"


def test_async_database_url_accepts_postgres_scheme() -> None:
    settings = Settings(database_url="postgres://user:pass@host:5432/db")

    assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"


def test_unknown_video_provider_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(database_url="postgresql://user:pass@host:5432/db", video_provider="youtube")
