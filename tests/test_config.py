from collections.abc import Callable
from uuid import UUID

import pytest
from pydantic import ValidationError

from vimeo_backend.core.config import Settings

MakeSettings = Callable[..., Settings]


def test_async_database_url_uses_asyncpg_driver(make_settings: MakeSettings) -> None:
    settings = make_settings(database_url="postgresql://user:pass@host:5432/db")

    assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"


def test_async_database_url_accepts_postgres_scheme(make_settings: MakeSettings) -> None:
    settings = make_settings(database_url="postgres://user:pass@host:5432/db")

    assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"


def test_unknown_video_provider_is_rejected(make_settings: MakeSettings) -> None:
    with pytest.raises(ValidationError):
        make_settings(video_provider="youtube")


def test_log_level_defaults_to_info(make_settings: MakeSettings) -> None:
    settings = make_settings()

    assert settings.log_level == "INFO"


def test_unknown_log_level_is_rejected(make_settings: MakeSettings) -> None:
    with pytest.raises(ValidationError):
        make_settings(log_level="LOUD")


@pytest.mark.parametrize("missing", ["supabase_url", "admin_user_id"])
def test_auth_settings_are_required(missing: str) -> None:
    values = {
        "database_url": "postgresql://user:pass@host:5432/db",
        "supabase_url": "https://test-project.supabase.co",
        "admin_user_id": "3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f",
    }
    del values[missing]

    with pytest.raises(ValidationError, match=missing):
        Settings(_env_file=None, **values)


@pytest.mark.parametrize(
    "url",
    [
        "http://test-project.supabase.co",
        "https://test-project.supabase.co/",
        "https://test-project.supabase.co/auth/v1",
        "test-project.supabase.co",
    ],
)
def test_invalid_supabase_url_is_rejected(make_settings: MakeSettings, url: str) -> None:
    with pytest.raises(ValidationError, match="supabase_url"):
        make_settings(supabase_url=url)


def test_supabase_auth_urls_are_built_from_project_url(make_settings: MakeSettings) -> None:
    settings = make_settings(supabase_url="https://abc.supabase.co")

    assert settings.supabase_auth_url == "https://abc.supabase.co/auth/v1"
    assert settings.supabase_jwks_url == "https://abc.supabase.co/auth/v1/.well-known/jwks.json"


def test_admin_user_id_is_read_as_uuid(make_settings: MakeSettings) -> None:
    settings = make_settings(admin_user_id="3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f")

    assert settings.admin_user_id == UUID("3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f")


def test_invalid_admin_user_id_is_rejected(make_settings: MakeSettings) -> None:
    with pytest.raises(ValidationError, match="admin_user_id"):
        make_settings(admin_user_id="admin@example.com")


def test_admin_require_mfa_defaults_to_true(make_settings: MakeSettings) -> None:
    settings = make_settings()

    assert settings.admin_require_mfa is True


def test_settings_errors_do_not_show_values(make_settings: MakeSettings) -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(database_url="postgresql://user:db-password@host:5432/db", supabase_url="not-a-url")

    assert "db-password" not in str(error.value)
    assert "not-a-url" not in str(error.value)


def test_mux_webhook_secret_is_optional_and_hidden(make_settings: MakeSettings) -> None:
    assert make_settings().mux_webhook_secret is None

    settings = make_settings(mux_webhook_secret="whsec-value")

    assert settings.mux_webhook_secret is not None
    assert settings.mux_webhook_secret.get_secret_value() == "whsec-value"
    assert "whsec-value" not in repr(settings)
