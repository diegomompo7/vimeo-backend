from collections.abc import Sequence

from fastapi import APIRouter, Depends, HTTPException, status

from vimeo_backend.auth.dependencies import require_admin
from vimeo_backend.catalog import service
from vimeo_backend.catalog.models import CatalogItem
from vimeo_backend.catalog.schemas import CatalogItemIn, CatalogItemOut, CatalogKind, CatalogOut
from vimeo_backend.db.session import SessionDep

public_router = APIRouter(prefix="/catalog", tags=["Catalog"])
admin_router = APIRouter(prefix="/admin/catalog", tags=["Admin Catalog"], dependencies=[Depends(require_admin)])


def _to_out(items: Sequence[CatalogItem]) -> list[CatalogItemOut]:
    return [CatalogItemOut.model_validate(item) for item in items]


@public_router.get("")
async def get_catalog(session: SessionDep) -> CatalogOut:
    return CatalogOut(
        artists=_to_out(await service.list_catalog_items(session, CatalogKind.ARTIST)),
        styles=_to_out(await service.list_catalog_items(session, CatalogKind.STYLE)),
        class_types=_to_out(await service.list_catalog_items(session, CatalogKind.CLASS_TYPE)),
        brandings=_to_out(await service.list_catalog_items(session, CatalogKind.BRANDING)),
    )


@admin_router.post("/{kind}", status_code=status.HTTP_201_CREATED)
async def create_catalog_item(kind: CatalogKind, payload: CatalogItemIn, session: SessionDep) -> CatalogItemOut:
    try:
        item = await service.create_item(session, kind, payload.name)
    except service.CatalogNameTakenError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Name already exists") from None
    return CatalogItemOut.model_validate(item)


@admin_router.patch("/{kind}/{item_id}")
async def update_catalog_item(
    kind: CatalogKind, item_id: int, payload: CatalogItemIn, session: SessionDep
) -> CatalogItemOut:
    try:
        item = await service.update_item(session, kind, item_id, payload.name)
    except service.CatalogItemNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found") from None
    except service.CatalogNameTakenError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Name already exists") from None
    return CatalogItemOut.model_validate(item)


@admin_router.delete("/{kind}/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_catalog_item(kind: CatalogKind, item_id: int, session: SessionDep) -> None:
    try:
        await service.delete_item(session, kind, item_id)
    except service.CatalogItemNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found") from None
    except service.CatalogItemInUseError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Item is used by one or more videos") from None
