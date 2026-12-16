from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class VideoStatus(StrEnum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"


@dataclass(frozen=True)
class PreparedUpload:
    upload_url: str
    upload_id: str | None = None
    video_id: str | None = None


@dataclass(frozen=True)
class ProviderVideoState:
    status: VideoStatus
    video_id: str | None = None
    playback_id: str | None = None
    duration_seconds: int | None = None
    thumbnail_url: str | None = None


class VideoProviderError(Exception):
    pass


class VideoProvider(Protocol):
    name: str

    async def create_upload(self, title: str, size_bytes: int) -> PreparedUpload: ...
    async def get_state(self, upload_id: str | None, video_id: str | None) -> ProviderVideoState: ...
    async def update_title(self, video_id: str, title: str) -> None: ...
    async def delete(self, video_id: str) -> None: ...
