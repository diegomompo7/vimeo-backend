from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from vimeo_backend.db.session import get_session
from vimeo_backend.main import app
from vimeo_backend.videos.providers.factory import get_video_provider


@pytest.fixture
def client() -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: None
    app.dependency_overrides[get_video_provider] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
