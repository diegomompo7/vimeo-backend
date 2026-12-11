from datetime import UTC, datetime
from typing import NoReturn

import pytest
from fastapi.testclient import TestClient

from vimeo_backend.videos import service
from vimeo_backend.videos.models import Video
from vimeo_backend.videos.providers.base import VideoProviderError
from vimeo_backend.videos.schemas import VideoCreateIn

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
VIDEO_PAYLOAD = {
    "title": "  Bachata combo  ",
    "artist_id": 1,
    "style_id": 2,
    "class_type_id": 3,
    "branding_id": 4,
    "size_bytes": 5000,
}


def make_video(**changes: object) -> Video:
    fields: dict[str, object] = {
        "id": 7,
        "title": "Bachata combo",
        "description": None,
        "artist_id": 1,
        "style_id": 2,
        "class_type_id": 3,
        "branding_id": 4,
        "provider": "mux",
        "status": "uploading",
        "is_published": True,
        "playback_id": None,
        "thumbnail_url": None,
        "duration_seconds": None,
        "size_bytes": 5000,
        "created_at": NOW,
        "updated_at": NOW,
    }
    return Video(**(fields | changes))


def raise_error(error: Exception):
    async def fake(*args: object, **kwargs: object) -> NoReturn:
        raise error

    return fake


def test_create_video_returns_201_with_upload_url(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    received: list[VideoCreateIn] = []

    async def fake_create_video(session: object, provider: object, data: VideoCreateIn) -> tuple[Video, str]:
        received.append(data)
        return make_video(), "https://upload.example/up1"

    monkeypatch.setattr(service, "create_video", fake_create_video)

    response = client.post("/admin/videos", json=VIDEO_PAYLOAD)

    assert response.status_code == 201
    body = response.json()
    assert body["upload_url"] == "https://upload.example/up1"
    assert body["video"]["id"] == 7
    assert body["video"]["status"] == "uploading"
    assert received[0].title == "Bachata combo"
    assert received[0].is_published is True


@pytest.mark.parametrize(
    "changes",
    [{"title": "   "}, {"size_bytes": 0}, {"artist_id": "abc"}],
)
def test_create_video_rejects_invalid_payload(client: TestClient, changes: dict[str, object]) -> None:
    response = client.post("/admin/videos", json=VIDEO_PAYLOAD | changes)

    assert response.status_code == 422


def test_refresh_status_returns_updated_video(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[int] = []

    async def fake_refresh_status(session: object, provider: object, video_id: int) -> Video:
        calls.append(video_id)
        return make_video(status="ready", playback_id="pb1", duration_seconds=125)

    monkeypatch.setattr(service, "refresh_status", fake_refresh_status)

    response = client.post("/admin/videos/7/refresh-status")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["playback_id"] == "pb1"
    assert calls == [7]


@pytest.mark.parametrize(
    ("url", "service_function", "error", "expected_status", "expected_detail"),
    [
        (
            "/admin/videos",
            "create_video",
            service.CatalogItemMissingError("style_id"),
            422,
            "style_id does not exist",
        ),
        ("/admin/videos", "create_video", VideoProviderError(), 502, "Video platform is not available"),
        ("/admin/videos/99/refresh-status", "refresh_status", service.VideoNotFoundError(), 404, "Video not found"),
        (
            "/admin/videos/7/refresh-status",
            "refresh_status",
            service.ProviderMismatchError(),
            409,
            "Video belongs to another platform",
        ),
        (
            "/admin/videos/7/refresh-status",
            "refresh_status",
            VideoProviderError(),
            502,
            "Video platform is not available",
        ),
    ],
)
def test_service_errors_are_translated_to_http_status(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    url: str,
    service_function: str,
    error: Exception,
    expected_status: int,
    expected_detail: str,
) -> None:
    monkeypatch.setattr(service, service_function, raise_error(error))

    response = client.post(url, json=VIDEO_PAYLOAD)

    assert response.status_code == expected_status
    assert response.json() == {"detail": expected_detail}
