from collections_abc import Sequence

from fastapi import APIRouter, HTTPException, status

from video_backend.catalog import service
from video_backend.catalog.models import CatalogItem
from video_backend.catalog.schemas import CatalogItemIn, CatalogItemOut, CatalogKind, CatalogOut
from video_backend.db.session import SessionDep

public_router = APIRouter(prefix="/catalog", tags=["Catalog"])
admin_router = APIRouter(prefix="/admin/catalog", tags=["Admin Catalog"])

def _to_out(items: Sequence[CatalogItem]) -> list[CatalogItemOut]:
    return [CatalogItemOut.model_validate(item) for item in items]

@public_router.get("")
async def get_catalog(session: SessionDep) -> CatalogOut:
    return CatalogOut(
        artists=_to_out(await service.list_items(session, CatalogKind.ARTIST)),
        styles=_to_out(await service.list_items(session, CatalogKind.STYLE)),
        class_types=_to_out(await service.list_items(session, CatalogKind.CLASS_TYPE)),
        brandings=_to_out(await service.list_items(session, CatalogKind.BRANDING)),
    )