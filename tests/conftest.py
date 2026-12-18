from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from vimeo_backend.auth.dependencies import require_admin
from vimeo_backend.auth.schemas import AdminOut
from vimeo_backend.core.config import Settings
from vimeo_backend.db.session import get_session
from vimeo_backend.main import app
from vimeo_backend.videos.providers.factory import get_video_provider

TEST_SETTINGS = {
    "database_url": "postgresql://user:pass@host:5432/db",
    "supabase_url": "https://test-project.supabase.co",
    "admin_user_id": "3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f",
}

TEST_ADMIN = AdminOut(user_id=TEST_SETTINGS["admin_user_id"], aal="aal2")


@pytest.fixture
def make_settings() -> Callable[..., Settings]:
    def _make_settings(**overrides: Any) -> Settings:
        return Settings(_env_file=None, **{**TEST_SETTINGS, **overrides})

    return _make_settings


@pytest.fixture
def client() -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: None
    app.dependency_overrides[get_video_provider] = lambda: None
    app.dependency_overrides[require_admin] = lambda: TEST_ADMIN
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
