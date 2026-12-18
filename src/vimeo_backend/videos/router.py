import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from vimeo_backend.auth.dependencies import require_admin
from vimeo_backend.db.session import SessionDep
from vimeo_backend.videos import service
from vimeo_backend.videos.providers.base import VideoProviderError
from vimeo_backend.videos.providers.factory import VideoProviderDep
from vimeo_backend.videos.schemas import (
    PublicVideoOut,
    VideoCreateIn,
    VideoFilters,
    VideoOut,
    VideoUpdateIn,
    VideoUploadOut,
)

logger = logging.getLogger(__name__)

public_router = APIRouter(prefix="/videos", tags=["Videos"])
admin_router = APIRouter(prefix="/admin/videos", tags=["Admin Videos"], dependencies=[Depends(require_admin)])

PROVIDER_UNAVAILABLE = "Video platform is not available"
VIDEO_NOT_FOUND = "Video not found"
PROVIDER_MISMATCH = "Video belongs to another platform"


def _provider_unavailable(error: VideoProviderError) -> HTTPException:
    logger.warning("Video platform failed: %s (cause: %r)", error, error.__cause__)
    return HTTPException(status.HTTP_502_BAD_GATEWAY, PROVIDER_UNAVAILABLE)


@public_router.get("")
async def list_videos(filters: Annotated[VideoFilters, Query()], session: SessionDep) -> list[PublicVideoOut]:
    videos = await service.list_public_videos(session, filters)
    return [PublicVideoOut.model_validate(video) for video in videos]


@public_router.get("/{video_id}")
async def get_video(video_id: int, session: SessionDep) -> PublicVideoOut:
    try:
        video = await service.get_public_video(session, video_id)
    except service.VideoNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
    return PublicVideoOut.model_validate(video)


@admin_router.get("")
async def list_admin_videos(session: SessionDep, provider: VideoProviderDep) -> list[VideoOut]:
    videos = await service.list_admin_videos(session, provider)
    return [VideoOut.model_validate(video) for video in videos]


@admin_router.get("/{video_id}")
async def get_admin_video(video_id: int, session: SessionDep) -> VideoOut:
    try:
        video = await service.get_video(session, video_id)
    except service.VideoNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
    return VideoOut.model_validate(video)


@admin_router.post("", status_code=status.HTTP_201_CREATED)
async def create_video(payload: VideoCreateIn, session: SessionDep, provider: VideoProviderDep) -> VideoUploadOut:
    try:
        video, upload_url = await service.create_video(session, provider, payload)
    except service.CatalogItemMissingError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{error.field} does not exist") from None
    except VideoProviderError as error:
        raise _provider_unavailable(error) from None
    return VideoUploadOut(video=VideoOut.model_validate(video), upload_url=upload_url)


@admin_router.post("/{video_id}/refresh-status")
async def refresh_video_status(video_id: int, session: SessionDep, provider: VideoProviderDep) -> VideoOut:
    try:
        video = await service.refresh_status(session, provider, video_id)
    except service.VideoNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
    except service.ProviderMismatchError:
        raise HTTPException(status.HTTP_409_CONFLICT, PROVIDER_MISMATCH) from None
    except VideoProviderError as error:
        raise _provider_unavailable(error) from None
    return VideoOut.model_validate(video)


@admin_router.patch("/{video_id}")
async def update_video(
    video_id: int, payload: VideoUpdateIn, session: SessionDep, provider: VideoProviderDep
) -> VideoOut:
    try:
        video = await service.update_video(session, provider, video_id, payload)
    except service.VideoNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
    except service.CatalogItemMissingError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{error.field} does not exist") from None
    except service.ProviderMismatchError:
        raise HTTPException(status.HTTP_409_CONFLICT, PROVIDER_MISMATCH) from None
    except VideoProviderError as error:
        raise _provider_unavailable(error) from None
    return VideoOut.model_validate(video)


@admin_router.delete("/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(video_id: int, session: SessionDep, provider: VideoProviderDep) -> None:
    try:
        await service.delete_video(session, provider, video_id)
    except service.VideoNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
    except service.ProviderMismatchError:
        raise HTTPException(status.HTTP_409_CONFLICT, PROVIDER_MISMATCH) from None
    except VideoProviderError as error:
        raise _provider_unavailable(error) from None
