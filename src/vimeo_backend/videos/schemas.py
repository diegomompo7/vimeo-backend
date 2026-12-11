from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

VideoTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class VideoCreateIn(BaseModel):
    title: VideoTitle
    description: str | None = None
    artist_id: int
    style_id: int
    class_type_id: int
    branding_id: int
    size_bytes: int = Field(gt=0)
    is_published: bool = True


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


class VideoUploadOut(BaseModel):
    video: VideoOut
    upload_url: str
