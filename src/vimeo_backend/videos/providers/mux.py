from typing import Any

import httpx

from vimeo_backend.videos.providers.base import (
    PreparedUpload,
    ProviderVideoState,
    VideoProviderError,
    VideoStatus,
)

MUX_API_URL = "https://api.mux.com"
MUX_TITLE_MAX_LENGTH = 512
UPLOAD_FAILED_STATUSES = {"errored", "cancelled", "timed_out"}


def create_mux_client(token_id: str, token_secret: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=MUX_API_URL, auth=(token_id, token_secret), timeout=10.0)


class MuxProvider:
    name = "mux"

    def __init__(self, client: httpx.AsyncClient, cors_origin: str, test_mode: bool = False) -> None:
        self._client = client
        self._cors_origin = cors_origin
        self._test_mode = test_mode

    async def create_upload(self, title: str, size_bytes: int) -> PreparedUpload:
        body = {
            "cors_origin": self._cors_origin,
            "test": self._test_mode,
            "new_asset_settings": {"playback_policies": ["public"], "meta": {"title": title[:MUX_TITLE_MAX_LENGTH]}},
        }
        upload = await self._request("POST", "/video/v1/uploads", body=body)
        return PreparedUpload(upload_url=upload["url"], upload_id=upload["id"])

    async def get_state(self, upload_id: str | None, video_id: str | None) -> ProviderVideoState:
        if video_id is None:
            if upload_id is None:
                raise VideoProviderError("Mux needs an upload id or an asset id")
            upload = await self._request("GET", f"/video/v1/uploads/{upload_id}")
            if upload["status"] in UPLOAD_FAILED_STATUSES:
                return ProviderVideoState(status=VideoStatus.ERROR)
            if upload["status"] != "asset_created":
                return ProviderVideoState(status=VideoStatus.UPLOADING)
            video_id = upload["asset_id"]

        asset = await self._request("GET", f"/video/v1/assets/{video_id}", allow_not_found=True)
        if not asset:
            return ProviderVideoState(status=VideoStatus.ERROR, video_id=video_id)
        return _asset_to_state(asset)

    async def update_title(self, video_id: str, title: str) -> None:
        body = {"meta": {"title": title[:MUX_TITLE_MAX_LENGTH]}}
        await self._request("PATCH", f"/video/v1/assets/{video_id}", body=body)

    async def delete(self, video_id: str) -> None:
        await self._request("DELETE", f"/video/v1/assets/{video_id}", allow_not_found=True)

    async def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None, allow_not_found: bool = False
    ) -> dict[str, Any]:
        try:
            response = await self._client.request(method, path, json=body)
        except httpx.HTTPError as error:
            raise VideoProviderError(f"Mux request failed: {method} {path}") from error
        if allow_not_found and response.status_code == httpx.codes.NOT_FOUND:
            return {}
        if response.is_error:
            raise VideoProviderError(f"Mux responded {response.status_code} to {method} {path}")
        if response.status_code == httpx.codes.NO_CONTENT:
            return {}
        return response.json()["data"]


def _asset_to_state(asset: dict[str, Any]) -> ProviderVideoState:
    asset_id = asset["id"]
    if asset["status"] == "errored":
        return ProviderVideoState(status=VideoStatus.ERROR, video_id=asset_id)
    if asset["status"] != "ready":
        return ProviderVideoState(status=VideoStatus.PROCESSING, video_id=asset_id)

    playback_id = asset["playback_ids"][0]["id"]
    duration = asset.get("duration")
    return ProviderVideoState(
        status=VideoStatus.READY,
        video_id=asset_id,
        playback_id=playback_id,
        duration_seconds=round(duration) if duration is not None else None,
        thumbnail_url=f"https://image.mux.com/{playback_id}/thumbnail.jpg",
    )
