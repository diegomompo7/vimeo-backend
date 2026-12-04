from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

CatalogName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class CatalogKind(StrEnum):
    ARTIST = "artist"
    STYLE = "style"
    CLASS_TYPE = "class_type"
    BRANDING = "branding"


class CatalogItemIn(BaseModel):
    name: CatalogName


class CatalogItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class CatalogOut(BaseModel):
    artists: list[CatalogItemOut]
    styles: list[CatalogItemOut]
    class_types: list[CatalogItemOut]
    brandings: list[CatalogItemOut]
