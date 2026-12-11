import pytest

from vimeo_backend.catalog.models import Artist, Branding, ClassType, Style
from vimeo_backend.videos import service
from vimeo_backend.videos.models import Video
from vimeo_backend.videos.providers.base import PreparedUpload, ProviderVideoState, VideoStatus
from vimeo_backend.videos.schemas import VideoCreateIn

pytestmark = pytest.mark.anyio


class FakeSession:
    def __init__(self, rows: list[object]) -> None:
        self.rows = {(type(row), row.id): row for row in rows}
        self.added: list[object] = []
        self.commits = 0

    async def get(self, model: type, key: int) -> object | None:
        return self.rows.get((model, key))

    def add(self, row: object) -> None:
        self.added.append(row)

    async def commit(self) -> None:
        self.commits += 1

    async def refresh(self, row: object) -> None:
        pass


class FakeProvider:
    name = "mux"

    def __init__(self, state: ProviderVideoState | None = None) -> None:
        self.state = state
        self.calls: list[tuple[object, ...]] = []

    async def create_upload(self, title: str, size_bytes: int) -> PreparedUpload:
        self.calls.append(("create_upload", title, size_bytes))
        return PreparedUpload(upload_url="https://upload.example/up1", upload_id="up1")

    async def get_state(self, upload_id: str | None, video_id: str | None) -> ProviderVideoState:
        self.calls.append(("get_state", upload_id, video_id))
        assert self.state is not None
        return self.state


def catalog_rows() -> list[object]:
    return [Artist(id=1, name="A"), Style(id=2, name="S"), ClassType(id=3, name="C"), Branding(id=4, name="B")]


def video_input() -> VideoCreateIn:
    return VideoCreateIn(
        title="Bachata combo", artist_id=1, style_id=2, class_type_id=3, branding_id=4, size_bytes=5000
    )


def saved_video(**changes: object) -> Video:
    fields: dict[str, object] = {"id": 7, "provider": "mux", "provider_upload_id": "up1", "status": "uploading"}
    return Video(**(fields | changes))


async def test_create_video_prepares_upload_and_saves_video() -> None:
    session = FakeSession(catalog_rows())
    provider = FakeProvider()

    video, upload_url = await service.create_video(session, provider, video_input())

    assert upload_url == "https://upload.example/up1"
    assert provider.calls == [("create_upload", "Bachata combo", 5000)]
    assert session.added == [video]
    assert session.commits == 1
    assert video.title == "Bachata combo"
    assert video.artist_id == 1
    assert video.size_bytes == 5000
    assert video.provider == "mux"
    assert video.provider_upload_id == "up1"
    assert video.provider_video_id is None
    assert video.status == VideoStatus.UPLOADING


async def test_create_video_with_missing_catalog_item_does_not_call_provider() -> None:
    rows = [row for row in catalog_rows() if not isinstance(row, Style)]
    session = FakeSession(rows)
    provider = FakeProvider()

    with pytest.raises(service.CatalogItemMissingError) as error:
        await service.create_video(session, provider, video_input())

    assert error.value.field == "style_id"
    assert provider.calls == []
    assert session.added == []


async def test_refresh_status_saves_provider_state() -> None:
    video = saved_video()
    session = FakeSession([video])
    provider = FakeProvider(
        ProviderVideoState(
            status=VideoStatus.READY,
            video_id="as1",
            playback_id="pb1",
            duration_seconds=125,
            thumbnail_url="https://image.mux.com/pb1/thumbnail.jpg",
        )
    )

    result = await service.refresh_status(session, provider, 7)

    assert result is video
    assert provider.calls == [("get_state", "up1", None)]
    assert video.status == VideoStatus.READY
    assert video.provider_video_id == "as1"
    assert video.playback_id == "pb1"
    assert video.duration_seconds == 125
    assert video.thumbnail_url == "https://image.mux.com/pb1/thumbnail.jpg"
    assert session.commits == 1


async def test_refresh_status_keeps_known_ids_when_state_has_none() -> None:
    video = saved_video(provider_video_id="as1", status="processing")
    session = FakeSession([video])
    provider = FakeProvider(ProviderVideoState(status=VideoStatus.PROCESSING))

    await service.refresh_status(session, provider, 7)

    assert provider.calls == [("get_state", "up1", "as1")]
    assert video.provider_video_id == "as1"
    assert video.status == VideoStatus.PROCESSING


@pytest.mark.parametrize("final_status", ["ready", "error"])
async def test_refresh_status_skips_provider_for_final_status(final_status: str) -> None:
    video = saved_video(status=final_status)
    session = FakeSession([video])
    provider = FakeProvider()

    result = await service.refresh_status(session, provider, 7)

    assert result is video
    assert provider.calls == []
    assert session.commits == 0


async def test_refresh_status_rejects_video_from_another_provider() -> None:
    session = FakeSession([saved_video(provider="vimeo")])
    provider = FakeProvider()

    with pytest.raises(service.ProviderMismatchError):
        await service.refresh_status(session, provider, 7)

    assert provider.calls == []


async def test_refresh_status_of_missing_video_raises() -> None:
    with pytest.raises(service.VideoNotFoundError):
        await service.refresh_status(FakeSession([]), FakeProvider(), 99)
