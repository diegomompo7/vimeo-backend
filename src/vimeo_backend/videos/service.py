import logging
from collections.abc import Mapping, Sequence

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from vimeo_backend.catalog.schemas import CatalogKind
from vimeo_backend.catalog.service import MODELS
from vimeo_backend.videos.models import Video
from vimeo_backend.videos.providers.base import VideoProvider, VideoProviderError, VideoStatus
from vimeo_backend.videos.schemas import VideoCreateIn, VideoFilters, VideoUpdateIn

logger = logging.getLogger(__name__)

CATALOG_FIELDS: dict[CatalogKind, str] = {
    CatalogKind.ARTIST: "artist_id",
    CatalogKind.STYLE: "style_id",
    CatalogKind.CLASS_TYPE: "class_type_id",
    CatalogKind.BRANDING: "branding_id",
}
FINAL_STATUSES = {VideoStatus.READY, VideoStatus.ERROR}


class VideoNotFoundError(Exception):
    pass


class CatalogItemMissingError(Exception):
    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


class ProviderMismatchError(Exception):
    pass


async def create_video(session: AsyncSession, provider: VideoProvider, data: VideoCreateIn) -> tuple[Video, str]:
    await _ensure_catalog_items_exist(session, data.model_dump())
    prepared = await provider.create_upload(data.title, data.size_bytes)
    video = Video(
        **data.model_dump(),
        provider=provider.name,
        provider_upload_id=prepared.upload_id,
        provider_video_id=prepared.video_id,
        status=VideoStatus.UPLOADING,
    )
    session.add(video)
    await session.commit()
    await session.refresh(video)
    return video, prepared.upload_url


async def refresh_status(session: AsyncSession, provider: VideoProvider, video_id: int) -> Video:
    video = await get_video(session, video_id)
    _ensure_same_provider(video, provider)
    if video.status in FINAL_STATUSES:
        return video

    await _sync_with_provider(video, provider)
    await session.commit()
    await session.refresh(video)
    return video


async def sync_from_webhook(
    session: AsyncSession, provider: VideoProvider, upload_id: str | None, video_id: str | None
) -> Video | None:
    """Update the video a platform notification is about, asking the platform for its real state."""
    conditions = []
    if video_id is not None:
        conditions.append(Video.provider_video_id == video_id)
    if upload_id is not None:
        conditions.append(Video.provider_upload_id == upload_id)
    if not conditions:
        return None

    query = select(Video).where(Video.provider == provider.name, or_(*conditions)).with_for_update()
    video = (await session.scalars(query)).first()
    if video is None:
        return None

    await _sync_with_provider(video, provider)
    await session.commit()
    return video


async def get_video(session: AsyncSession, video_id: int) -> Video:
    video = await session.get(Video, video_id)
    if video is None:
        raise VideoNotFoundError
    return video


async def list_admin_videos(session: AsyncSession, provider: VideoProvider) -> Sequence[Video]:
    result = await session.scalars(select(Video).order_by(Video.created_at.desc()))
    videos = result.all()

    synced: list[Video] = []
    for video in videos:
        if video.provider == provider.name and video.status not in FINAL_STATUSES:
            try:
                await _sync_with_provider(video, provider)
            except VideoProviderError as error:
                logger.warning("Could not sync video %s: %s (cause: %r)", video.id, error, error.__cause__)
            else:
                synced.append(video)
    if synced:
        await session.commit()
        for video in synced:
            await session.refresh(video)
    return videos


async def update_video(session: AsyncSession, provider: VideoProvider, video_id: int, data: VideoUpdateIn) -> Video:
    video = await get_video(session, video_id)
    changes = data.model_dump(exclude_unset=True)
    await _ensure_catalog_items_exist(session, changes)

    new_title = changes.get("title")
    if new_title is not None and new_title != video.title and video.provider_video_id is not None:
        _ensure_same_provider(video, provider)
        await provider.update_title(video.provider_video_id, new_title)

    for field, value in changes.items():
        setattr(video, field, value)
    await session.commit()
    await session.refresh(video)
    return video


async def delete_video(session: AsyncSession, provider: VideoProvider, video_id: int) -> None:
    video = await get_video(session, video_id)
    _ensure_same_provider(video, provider)

    provider_video_id = video.provider_video_id
    if provider_video_id is None and video.provider_upload_id is not None:
        state = await provider.get_state(video.provider_upload_id, None)
        provider_video_id = state.video_id
    if provider_video_id is not None:
        await provider.delete(provider_video_id)

    await session.delete(video)
    await session.commit()


async def list_public_videos(session: AsyncSession, filters: VideoFilters) -> Sequence[Video]:
    query = select(Video).where(Video.status == VideoStatus.READY, Video.is_published.is_(True))
    for field, value in filters.model_dump(exclude_none=True).items():
        query = query.where(getattr(Video, field) == value)
    result = await session.scalars(query.order_by(Video.created_at.desc()))
    return result.all()


async def get_public_video(session: AsyncSession, video_id: int) -> Video:
    video = await get_video(session, video_id)
    if video.status != VideoStatus.READY or not video.is_published:
        raise VideoNotFoundError
    return video


async def _sync_with_provider(video: Video, provider: VideoProvider) -> None:
    state = await provider.get_state(video.provider_upload_id, video.provider_video_id)
    video.status = state.status
    if state.video_id is not None:
        video.provider_video_id = state.video_id
    if state.playback_id is not None:
        video.playback_id = state.playback_id
    if state.duration_seconds is not None:
        video.duration_seconds = state.duration_seconds
    if state.thumbnail_url is not None:
        video.thumbnail_url = state.thumbnail_url


def _ensure_same_provider(video: Video, provider: VideoProvider) -> None:
    if video.provider != provider.name:
        raise ProviderMismatchError


async def _ensure_catalog_items_exist(session: AsyncSession, values: Mapping[str, object]) -> None:
    for kind, field in CATALOG_FIELDS.items():
        if field in values and await session.get(MODELS[kind], values[field]) is None:
            raise CatalogItemMissingError(field)
