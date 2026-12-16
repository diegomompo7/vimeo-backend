from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

VideoTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
NULLABLE_FIELDS = {"description"}


class VideoCreateIn(BaseModel):
    title: VideoTitle
    description: str | None = None
    artist_id: int
    style_id: int
    class_type_id: int
    branding_id: int
    size_bytes: int = Field(gt=0)
    is_published: bool = True


class VideoUpdateIn(BaseModel):
    title: VideoTitle | None = None
    description: str | None = None
    artist_id: int | None = None
    style_id: int | None = None
    class_type_id: int | None = None
    branding_id: int | None = None
    is_published: bool | None = None

    @model_validator(mode="after")
    def reject_null_values(self) -> Self:
        for field in self.model_fields_set - NULLABLE_FIELDS:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class VideoFilters(BaseModel):
    artist_id: int | None = None
    style_id: int | None = None
    class_type_id: int | None = None
    branding_id: int | None = None


class VideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    artist_id: int
    style_id: int
    class_type_id: int
    branding_id: int
    provider: str
    status: str
    is_published: bool
    playback_id: str | None
    thumbnail_url: str | None
    duration_seconds: int | None
    size_bytes: int
    created_at: datetime
    updated_at: datetime


class PublicVideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    artist_id: int
    style_id: int
    class_type_id: int
    branding_id: int
    provider: str
    playback_id: str
    thumbnail_url: str | None
    duration_seconds: int | None
    created_at: datetime


class VideoUploadOut(BaseModel):
    video: VideoOut
    upload_url: str
