import json

import httpx
import pytest

from vimeo_backend.videos.providers.base import ProviderVideoState, VideoProviderError, VideoStatus
from vimeo_backend.videos.providers.mux import MuxProvider

pytestmark = pytest.mark.anyio

Responses = dict[tuple[str, str], httpx.Response]


def make_provider(responses: Responses, sent: list[httpx.Request], test_mode: bool = False) -> MuxProvider:
    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return responses[(request.method, request.url.path)]

    client = httpx.AsyncClient(base_url="https://api.mux.com", transport=httpx.MockTransport(handler))
    return MuxProvider(client, cors_origin="http://localhost:5173", test_mode=test_mode)


async def test_create_upload_sends_settings_and_returns_upload() -> None:
    sent: list[httpx.Request] = []
    responses = {
        ("POST", "/video/v1/uploads"): httpx.Response(
            201, json={"data": {"id": "up1", "url": "https://storage.example/up1", "status": "waiting"}}
        )
    }
    provider = make_provider(responses, sent, test_mode=True)

    prepared = await provider.create_upload("Bachata combo", size_bytes=1000)

    assert prepared.upload_url == "https://storage.example/up1"
    assert prepared.upload_id == "up1"
    assert prepared.video_id is None
    assert json.loads(sent[0].content) == {
        "cors_origin": "http://localhost:5173",
        "test": True,
        "new_asset_settings": {"playback_policies": ["public"], "meta": {"title": "Bachata combo"}},
    }


async def test_get_state_while_upload_is_waiting() -> None:
    sent: list[httpx.Request] = []
    responses = {("GET", "/video/v1/uploads/up1"): httpx.Response(200, json={"data": {"status": "waiting"}})}
    provider = make_provider(responses, sent)

    state = await provider.get_state(upload_id="up1", video_id=None)

    assert state == ProviderVideoState(status=VideoStatus.UPLOADING)
    assert len(sent) == 1


@pytest.mark.parametrize("upload_status", ["errored", "cancelled", "timed_out"])
async def test_get_state_when_upload_failed(upload_status: str) -> None:
    responses = {("GET", "/video/v1/uploads/up1"): httpx.Response(200, json={"data": {"status": upload_status}})}
    provider = make_provider(responses, [])

    state = await provider.get_state(upload_id="up1", video_id=None)

    assert state == ProviderVideoState(status=VideoStatus.ERROR)


async def test_get_state_follows_upload_to_asset() -> None:
    responses = {
        ("GET", "/video/v1/uploads/up1"): httpx.Response(
            200, json={"data": {"status": "asset_created", "asset_id": "as1"}}
        ),
        ("GET", "/video/v1/assets/as1"): httpx.Response(200, json={"data": {"id": "as1", "status": "preparing"}}),
    }
    provider = make_provider(responses, [])

    state = await provider.get_state(upload_id="up1", video_id=None)

    assert state == ProviderVideoState(status=VideoStatus.PROCESSING, video_id="as1")


async def test_get_state_when_asset_is_ready() -> None:
    asset = {"id": "as1", "status": "ready", "duration": 125.4, "playback_ids": [{"id": "pb1", "policy": "public"}]}
    responses = {("GET", "/video/v1/assets/as1"): httpx.Response(200, json={"data": asset})}
    provider = make_provider(responses, [])

    state = await provider.get_state(upload_id="up1", video_id="as1")

    assert state == ProviderVideoState(
        status=VideoStatus.READY,
        video_id="as1",
        playback_id="pb1",
        duration_seconds=125,
        thumbnail_url="https://image.mux.com/pb1/thumbnail.jpg",
    )


async def test_get_state_when_asset_errored() -> None:
    responses = {
        ("GET", "/video/v1/assets/as1"): httpx.Response(200, json={"data": {"id": "as1", "status": "errored"}})
    }
    provider = make_provider(responses, [])

    state = await provider.get_state(upload_id=None, video_id="as1")

    assert state == ProviderVideoState(status=VideoStatus.ERROR, video_id="as1")


async def test_get_state_when_asset_was_deleted() -> None:
    responses = {("GET", "/video/v1/assets/as1"): httpx.Response(404, json={"error": {"type": "not_found"}})}
    provider = make_provider(responses, [])

    state = await provider.get_state(upload_id="up1", video_id="as1")

    assert state == ProviderVideoState(status=VideoStatus.ERROR, video_id="as1")


async def test_get_state_without_ids_raises() -> None:
    provider = make_provider({}, [])

    with pytest.raises(VideoProviderError):
        await provider.get_state(upload_id=None, video_id=None)


async def test_update_title_patches_asset_meta() -> None:
    sent: list[httpx.Request] = []
    responses = {("PATCH", "/video/v1/assets/as1"): httpx.Response(200, json={"data": {"id": "as1"}})}
    provider = make_provider(responses, sent)

    await provider.update_title("as1", "New title")

    assert json.loads(sent[0].content) == {"meta": {"title": "New title"}}


@pytest.mark.parametrize("status_code", [204, 404])
async def test_delete_accepts_deleted_or_missing_asset(status_code: int) -> None:
    sent: list[httpx.Request] = []
    responses = {("DELETE", "/video/v1/assets/as1"): httpx.Response(status_code)}
    provider = make_provider(responses, sent)

    await provider.delete("as1")

    assert len(sent) == 1


async def test_mux_error_response_raises_provider_error() -> None:
    responses = {("GET", "/video/v1/assets/as1"): httpx.Response(500)}
    provider = make_provider(responses, [])

    with pytest.raises(VideoProviderError):
        await provider.get_state(upload_id=None, video_id="as1")


async def test_network_error_raises_provider_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Mux is unreachable", request=request)

    client = httpx.AsyncClient(base_url="https://api.mux.com", transport=httpx.MockTransport(handler))
    provider = MuxProvider(client, cors_origin="*")

    with pytest.raises(VideoProviderError):
        await provider.delete("as1")
