from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, Request

from vimeo_backend.core.config import Settings
from vimeo_backend.videos.providers.base import VideoProvider
from vimeo_backend.videos.providers.mux import MuxProvider, create_mux_client


@asynccontextmanager
async def open_video_provider(settings: Settings) -> AsyncGenerator[VideoProvider]:
    if not settings.mux_token_id or not settings.mux_token_secret:
        raise RuntimeError("MUX_TOKEN_ID and MUX_TOKEN_SECRET are required when VIDEO_PROVIDER=mux")
    async with create_mux_client(settings.mux_token_id, settings.mux_token_secret) as client:
        yield MuxProvider(client, cors_origin=settings.video_upload_cors_origin, test_mode=settings.mux_test_mode)


def get_video_provider(request: Request) -> VideoProvider:
    return request.app.state.video_provider


VideoProviderDep = Annotated[VideoProvider, Depends(get_video_provider)]
