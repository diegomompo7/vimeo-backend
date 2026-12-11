from fastapi import APIRouter, HTTPException, status

from vimeo_backend.db.session import SessionDep
from vimeo_backend.videos import service
from vimeo_backend.videos.providers.base import VideoProviderError
from vimeo_backend.videos.providers.factory import VideoProviderDep
from vimeo_backend.videos.schemas import VideoCreateIn, VideoOut, VideoUploadOut

admin_router = APIRouter(prefix="/admin/videos", tags=["Admin Videos"])

PROVIDER_UNAVAILABLE = "Video platform is not available"


@admin_router.post("", status_code=status.HTTP_201_CREATED)
async def create_video(payload: VideoCreateIn, session: SessionDep, provider: VideoProviderDep) -> VideoUploadOut:
    try:
        video, upload_url = await service.create_video(session, provider, payload)
    except service.CatalogItemMissingError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{error.field} does not exist") from None
    except VideoProviderError:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, PROVIDER_UNAVAILABLE) from None
    return VideoUploadOut(video=VideoOut.model_validate(video), upload_url=upload_url)


@admin_router.post("/{video_id}/refresh-status")
async def refresh_video_status(video_id: int, session: SessionDep, provider: VideoProviderDep) -> VideoOut:
    try:
        video = await service.refresh_status(session, provider, video_id)
    except service.VideoNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Video not found") from None
    except service.ProviderMismatchError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Video belongs to another platform") from None
    except VideoProviderError:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, PROVIDER_UNAVAILABLE) from None
    return VideoOut.model_validate(video)
