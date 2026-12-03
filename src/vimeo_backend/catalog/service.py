from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from video_backend.catalog.models import Artist, Branding, CatalogItem, ClassType, Style
from video_backend.catalog.schemas import CatalogKind
from video_backend.videos.models import Video

MODELS: dict[CatalogKind, type[CatalogItem]] = {
    CatalogKind.ARTIST: Artist,
    CatalogKind.STYLE: Style,
    CatalogKind.CLASS_TYPE: ClassType,
    CatalogKind.BRANDING: Branding,
}

VIDEO_COLUMNS: dict[CatalogKind, InstrumentedAttribute[int]] = {
    CatalogKind.ARTIST: Video.artist_id,
    CatalogKind.STYLE: Video.style_id,
    CatalogKind.CLASS_TYPE: Video.class_type_id,
    CatalogKind.BRANDING: Video.branding_id,
}

class CatalogItemNotFoundError(Exception):
    pass

class CatalogNameTakenError(Exception):
    pass

class CatalogItemInUseError(Exception):
    pass

async def list_catalog_items(
    session: AsyncSession, kind: CatalogKind
) -> Sequence[CatalogItem]:
    model = MODELS[kind]
    result = await session.scalars(select(model).order_by(model.name))
    return result.all()

async def create_item(session: AsyncSession, kind: CatalogKind, name: str) -> CatalogItem:
    model = MODELS[kind]
    await _ensure_name_available(session, model, name)
    item = model(name=name)
    session.add(item)
    await session.commit()
    return item

async def update_item(session: AsyncSession, kind: CatalogKind, item_id: int, name: str) -> CatalogItem:
    item = await _get_item(session, kind, item_id)
    await _ensure_name_available(session, MODELS[kind], name, exclude_id=item_id)
    item.name = name
    await session.commit()
    return item

async def delete_item(session: AsyncSession, kind: CatalogKind, item_id: int) -> None:
    item = await _get_item(session, kind, item_id)
    videos_using_item = await session.scalar(
        select(func.count().select_from(Video)).where(VIDEO_COLUMNS[kind] == item_id))
    if videos_using_item:
        raise CatalogItemInUseError
    await session.delete(item)
    await session.commit()

async def _get_item(session: AsyncSession, kind: CatalogKind, item_id: int) -> CatalogItem:
    item = await session.get(MODELS[kind], item_id)
    if item is None:
        raise CatalogItemNotFoundError
    return item

async def _ensure_name_available(
        session: AsyncSession, 
        model: type[CatalogItem], 
        name: str, 
        exclude_id: int | None = None,
) -> None:
    query = select(model.id).where(func.lower(model.name) == name.lower())
    if exclude_id is not None:
        query = query.where(model.id != exclude_id)
    if await session.scalar(query) is not None:
        raise CatalogNameTakenError