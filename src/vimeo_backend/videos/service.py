from sqlalchemy.ext.asyncio import AsyncSession

from vimeo_backend.catalog.schemas import CatalogKind
from vimeo_backend.catalog.service import MODELS
from vimeo_backend.videos.models import Video
from vimeo_backend.videos.providers.base import VideoProvider, VideoStatus
from vimeo_backend.videos.schemas import VideoCreateIn

CATALOG_FIELDS: dict[CatalogKind, str] = {
    CatalogKind.ARTIST: "artist_id",
    CatalogKind.STYLE: "style_id",
    CatalogKind.CLASS_TYPE: "class_type_id",
    CatalogKind.BRANDING: "branding_id"
}
FINAL_STATUES = {VideoStatus.READY, VideoStatus.ERROR}

class VideoNotFoundError(Exception):
    pass

class CatalogItemMissingError(Exception):
    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field

class ProviderMismatchError(Exception):
    pass

async def create_video(session: AsyncSession, provider: VideoProvider, data: VideoCreateIn) -> tuple[Video, str]:
    await _ensure_catalog_items_exist(session, data)
    prepared = await provider.create_upload(data.title, data.size_bytes)
    video = Video (
        **data.model_dump(),
        provider=provider.name,
        provider_upload_id=provider.upload_id,
        provider_video_id=prepared.video_id,
        status=VideoStatus.UPLOADING
    )
    session.add(video)
    await session.commit()
    await session.refresh(video)
    return video, prepared.upload_url

async def refresh_status(session: AsyncSession, provider: VideoProvider, video_id: int) -> Video:
    video = await get_video(session, video_id)
    if video.provider != provider.name:
        raise ProviderMismatchError
    if video.status in FINAL_STATUES:
        return video

    state= await provider.get_state(video.provider_upload_id, video.provider_video_id)
    video.status = state.status

    if state.video_id is not None:
       video.provider_video_id = state.video_id
    if state.playback_id is not None:
        video.playback_id = state.playback_id
    if state.duration_seconds is not None:
        video.duration_seconds = state.duration_seconds
    if state.thumbnail_url is not None:
        video.thumbnail_url = state.thumbnail_url
    await session.commit()
    await session.refresh(video)
    return video

    async def get_video(session: AsyncSession, video_id: int) -> Video:
        video = await session.get(Video, video_id)
        if video is None:
            raise VideoNotFoundError
        return video

    async def _ensure_catalog_items_exist(session: AsyncSession, data: VideoCreateIn) -> None:
        for kind, field in CATALOG_FIELDS.items():
            if await session.get(MODELS[kind], getattr(data,field)) is None:
                raise CatalogItemMissingError(field)

