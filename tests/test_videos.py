import hashlib
import hmac
import json
import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import NoReturn

import pytest
from fastapi.testclient import TestClient

from vimeo_backend.core.config import Settings, get_settings
from vimeo_backend.main import app
from vimeo_backend.videos import service
from vimeo_backend.videos.models import Video
from vimeo_backend.videos.providers.base import VideoProviderError
from vimeo_backend.videos.schemas import VideoCreateIn, VideoFilters, VideoUpdateIn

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


def test_list_public_videos_passes_filters(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    received: list[VideoFilters] = []

    async def fake_list_public_videos(session: object, filters: VideoFilters) -> list[Video]:
        received.append(filters)
        return [make_video(status="ready", playback_id="pb1")]

    monkeypatch.setattr(service, "list_public_videos", fake_list_public_videos)

    response = client.get("/videos", params={"artist_id": 1, "style_id": 2})

    assert response.status_code == 200
    body = response.json()
    assert [video["id"] for video in body] == [7]
    assert body[0]["playback_id"] == "pb1"
    assert "size_bytes" not in body[0]
    assert "status" not in body[0]
    assert received == [VideoFilters(artist_id=1, style_id=2)]


def test_list_public_videos_rejects_invalid_filter(client: TestClient) -> None:
    response = client.get("/videos", params={"artist_id": "abc"})

    assert response.status_code == 422


def test_get_public_video(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_get_public_video(session: object, video_id: int) -> Video:
        return make_video(id=video_id, status="ready", playback_id="pb1")

    monkeypatch.setattr(service, "get_public_video", fake_get_public_video)

    response = client.get("/videos/12")

    assert response.status_code == 200
    assert response.json()["id"] == 12


def test_list_admin_videos(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_list_admin_videos(session: object, provider: object) -> list[Video]:
        return [make_video(id=2), make_video(id=1)]

    monkeypatch.setattr(service, "list_admin_videos", fake_list_admin_videos)

    response = client.get("/admin/videos")

    assert response.status_code == 200
    assert [video["id"] for video in response.json()] == [2, 1]
    assert response.json()[0]["status"] == "uploading"


def test_get_admin_video(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_get_video(session: object, video_id: int) -> Video:
        return make_video(id=video_id)

    monkeypatch.setattr(service, "get_video", fake_get_video)

    response = client.get("/admin/videos/7")

    assert response.status_code == 200
    assert response.json()["size_bytes"] == 5000


def test_update_video_sends_only_received_fields(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    received: list[VideoUpdateIn] = []

    async def fake_update_video(session: object, provider: object, video_id: int, data: VideoUpdateIn) -> Video:
        received.append(data)
        return make_video(title="New title", is_published=False)

    monkeypatch.setattr(service, "update_video", fake_update_video)

    response = client.patch("/admin/videos/7", json={"title": " New title ", "is_published": False})

    assert response.status_code == 200
    assert response.json()["title"] == "New title"
    assert received[0].model_dump(exclude_unset=True) == {"title": "New title", "is_published": False}


@pytest.mark.parametrize(
    "payload",
    [{"title": None}, {"title": "  "}, {"artist_id": None}, {"is_published": None}],
)
def test_update_video_rejects_invalid_payload(client: TestClient, payload: dict[str, object]) -> None:
    response = client.patch("/admin/videos/7", json=payload)

    assert response.status_code == 422


def test_update_video_allows_clearing_description(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_update_video(session: object, provider: object, video_id: int, data: VideoUpdateIn) -> Video:
        return make_video()

    monkeypatch.setattr(service, "update_video", fake_update_video)

    response = client.patch("/admin/videos/7", json={"description": None})

    assert response.status_code == 200


def test_delete_video_returns_204(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[int] = []

    async def fake_delete_video(session: object, provider: object, video_id: int) -> None:
        calls.append(video_id)

    monkeypatch.setattr(service, "delete_video", fake_delete_video)

    response = client.delete("/admin/videos/7")

    assert response.status_code == 204
    assert calls == [7]


@pytest.mark.parametrize(
    ("method", "url", "service_function", "error", "expected_status", "expected_detail"),
    [
        ("GET", "/videos/99", "get_public_video", service.VideoNotFoundError(), 404, "Video not found"),
        ("GET", "/admin/videos/99", "get_video", service.VideoNotFoundError(), 404, "Video not found"),
        ("PATCH", "/admin/videos/99", "update_video", service.VideoNotFoundError(), 404, "Video not found"),
        (
            "PATCH",
            "/admin/videos/7",
            "update_video",
            service.CatalogItemMissingError("artist_id"),
            422,
            "artist_id does not exist",
        ),
        (
            "PATCH",
            "/admin/videos/7",
            "update_video",
            service.ProviderMismatchError(),
            409,
            "Video belongs to another platform",
        ),
        ("PATCH", "/admin/videos/7", "update_video", VideoProviderError(), 502, "Video platform is not available"),
        ("DELETE", "/admin/videos/99", "delete_video", service.VideoNotFoundError(), 404, "Video not found"),
        (
            "DELETE",
            "/admin/videos/7",
            "delete_video",
            service.ProviderMismatchError(),
            409,
            "Video belongs to another platform",
        ),
        ("DELETE", "/admin/videos/7", "delete_video", VideoProviderError(), 502, "Video platform is not available"),
    ],
)
def test_read_update_delete_errors_are_translated(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    url: str,
    service_function: str,
    error: Exception,
    expected_status: int,
    expected_detail: str,
) -> None:
    monkeypatch.setattr(service, service_function, raise_error(error))

    response = client.request(method, url, json={"title": "New"} if method == "PATCH" else None)

    assert response.status_code == expected_status
    assert response.json() == {"detail": expected_detail}


def test_provider_error_is_logged(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    error = VideoProviderError("Mux responded 404 to PATCH /video/v1/assets/as1")
    monkeypatch.setattr(service, "update_video", raise_error(error))

    response = client.patch("/admin/videos/7", json={"title": "New"})

    assert response.status_code == 502
    assert caplog.record_tuples == [
        (
            "vimeo_backend.videos.router",
            logging.WARNING,
            "Video platform failed: Mux responded 404 to PATCH /video/v1/assets/as1 (cause: None)",
        )
    ]


WEBHOOK_SECRET = "test-webhook-secret"
ASSET_READY_EVENT = {
    "type": "video.asset.ready",
    "object": {"type": "asset", "id": "as1"},
    "data": {"id": "as1", "upload_id": "up1"},
}


def signed_headers(body: bytes, secret: str = WEBHOOK_SECRET) -> dict[str, str]:
    timestamp = str(int(time.time()))
    signature = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
    return {"Mux-Signature": f"t={timestamp},v1={signature}", "Content-Type": "application/json"}


@pytest.fixture
def webhook_secret(make_settings: Callable[..., Settings]) -> None:
    app.dependency_overrides[get_settings] = lambda: make_settings(mux_webhook_secret=WEBHOOK_SECRET)


@pytest.fixture
def webhook_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str | None, str | None]]:
    calls: list[tuple[str | None, str | None]] = []

    async def fake_sync_from_webhook(
        session: object, provider: object, upload_id: str | None, video_id: str | None
    ) -> None:
        calls.append((upload_id, video_id))

    monkeypatch.setattr(service, "sync_from_webhook", fake_sync_from_webhook)
    return calls


@pytest.mark.usefixtures("webhook_secret")
def test_mux_webhook_syncs_the_video(client: TestClient, webhook_calls: list[tuple[str | None, str | None]]) -> None:
    body = json.dumps(ASSET_READY_EVENT).encode()

    response = client.post("/webhooks/mux", content=body, headers=signed_headers(body))

    assert response.status_code == 204
    assert webhook_calls == [("up1", "as1")]


@pytest.mark.usefixtures("webhook_secret")
@pytest.mark.parametrize("secret", [None, "another-secret"])
def test_mux_webhook_rejects_missing_or_wrong_signature(
    client: TestClient, webhook_calls: list[tuple[str | None, str | None]], secret: str | None
) -> None:
    body = json.dumps(ASSET_READY_EVENT).encode()
    headers = {"Content-Type": "application/json"} if secret is None else signed_headers(body, secret)

    response = client.post("/webhooks/mux", content=body, headers=headers)

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid webhook signature"}
    assert webhook_calls == []


@pytest.mark.usefixtures("webhook_secret")
@pytest.mark.parametrize("body", [b'{"type": "video.asset.track.ready", "data": {"id": "tr1"}}', b"not json"])
def test_mux_webhook_ignores_other_events(
    client: TestClient, webhook_calls: list[tuple[str | None, str | None]], body: bytes
) -> None:
    response = client.post("/webhooks/mux", content=body, headers=signed_headers(body))

    assert response.status_code == 204
    assert webhook_calls == []


@pytest.mark.parametrize("secret", [None, ""])
def test_mux_webhook_without_secret_is_unavailable(
    client: TestClient,
    make_settings: Callable[..., Settings],
    webhook_calls: list[tuple[str | None, str | None]],
    caplog: pytest.LogCaptureFixture,
    secret: str | None,
) -> None:
    app.dependency_overrides[get_settings] = lambda: make_settings(mux_webhook_secret=secret)
    body = json.dumps(ASSET_READY_EVENT).encode()

    response = client.post("/webhooks/mux", content=body, headers=signed_headers(body, secret=""))

    assert response.status_code == 503
    assert response.json() == {"detail": "Webhook is not configured"}
    assert webhook_calls == []
    assert "MUX_WEBHOOK_SECRET is not set" in caplog.text


@pytest.mark.usefixtures("webhook_secret")
def test_mux_webhook_asks_for_retry_when_provider_fails(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "sync_from_webhook", raise_error(VideoProviderError("Mux is down")))
    body = json.dumps(ASSET_READY_EVENT).encode()

    response = client.post("/webhooks/mux", content=body, headers=signed_headers(body))

    assert response.status_code == 502
    assert response.json() == {"detail": "Video platform is not available"}
