import logging

import pytest
from sqlalchemy import Select

from vimeo_backend.catalog.models import Artist, Branding, ClassType, Style
from vimeo_backend.videos import service
from vimeo_backend.videos.models import Video
from vimeo_backend.videos.providers.base import PreparedUpload, ProviderVideoState, VideoProviderError, VideoStatus
from vimeo_backend.videos.schemas import VideoCreateIn, VideoFilters, VideoUpdateIn

pytestmark = pytest.mark.anyio


class FakeResult:
    def __init__(self, rows: list[object]) -> None:
        self.rows = rows

    def all(self) -> list[object]:
        return self.rows

    def first(self) -> object | None:
        return self.rows[0] if self.rows else None


class FakeSession:
    def __init__(self, rows: list[object]) -> None:
        self.rows = {(type(row), row.id): row for row in rows}
        self.added: list[object] = []
        self.deleted: list[object] = []
        self.refreshed: list[object] = []
        self.queries: list[Select] = []
        self.commits = 0

    async def get(self, model: type, key: int) -> object | None:
        return self.rows.get((model, key))

    async def scalars(self, query: Select) -> FakeResult:
        self.queries.append(query)
        return FakeResult([row for row in self.rows.values() if isinstance(row, Video)])

    def add(self, row: object) -> None:
        self.added.append(row)

    async def delete(self, row: object) -> None:
        self.deleted.append(row)

    async def commit(self) -> None:
        self.commits += 1

    async def refresh(self, row: object) -> None:
        self.refreshed.append(row)


class FakeProvider:
    name = "mux"

    def __init__(self, state: ProviderVideoState | None = None, error: Exception | None = None) -> None:
        self.state = state
        self.error = error
        self.calls: list[tuple[object, ...]] = []

    async def create_upload(self, title: str, size_bytes: int) -> PreparedUpload:
        self.calls.append(("create_upload", title, size_bytes))
        return PreparedUpload(upload_url="https://upload.example/up1", upload_id="up1")

    async def get_state(self, upload_id: str | None, video_id: str | None) -> ProviderVideoState:
        self.calls.append(("get_state", upload_id, video_id))
        if self.error is not None:
            raise self.error
        assert self.state is not None
        return self.state

    async def update_title(self, video_id: str, title: str) -> None:
        self.calls.append(("update_title", video_id, title))

    async def delete(self, video_id: str) -> None:
        self.calls.append(("delete", video_id))


def to_sql(query: Select) -> str:
    return str(query.compile(compile_kwargs={"literal_binds": True}))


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


async def test_sync_from_webhook_saves_provider_state_even_for_final_status() -> None:
    video = saved_video(provider_video_id="as1", status="ready")
    session = FakeSession([video])
    provider = FakeProvider(ProviderVideoState(status=VideoStatus.ERROR, video_id="as1"))

    result = await service.sync_from_webhook(session, provider, upload_id="up1", video_id="as1")

    assert result is video
    assert provider.calls == [("get_state", "up1", "as1")]
    assert video.status == VideoStatus.ERROR
    assert session.commits == 1
    sql = to_sql(session.queries[0])
    assert "videos.provider = 'mux'" in sql
    assert "videos.provider_video_id = 'as1' OR videos.provider_upload_id = 'up1'" in sql
    assert sql.endswith("FOR UPDATE")


async def test_sync_from_webhook_searches_only_by_known_ids() -> None:
    session = FakeSession([saved_video()])
    provider = FakeProvider(ProviderVideoState(status=VideoStatus.PROCESSING, video_id="as1"))

    await service.sync_from_webhook(session, provider, upload_id="up1", video_id=None)

    sql = to_sql(session.queries[0])
    assert "videos.provider_upload_id = 'up1'" in sql
    assert "provider_video_id =" not in sql


async def test_sync_from_webhook_ignores_unknown_video() -> None:
    session = FakeSession([])
    provider = FakeProvider()

    result = await service.sync_from_webhook(session, provider, upload_id="up9", video_id="as9")

    assert result is None
    assert provider.calls == []
    assert session.commits == 0


async def test_sync_from_webhook_without_ids_does_not_query() -> None:
    session = FakeSession([saved_video()])

    result = await service.sync_from_webhook(session, FakeProvider(), upload_id=None, video_id=None)

    assert result is None
    assert session.queries == []


async def test_sync_from_webhook_does_not_save_when_provider_fails() -> None:
    video = saved_video()
    session = FakeSession([video])
    provider = FakeProvider(error=VideoProviderError("Mux is down"))

    with pytest.raises(VideoProviderError):
        await service.sync_from_webhook(session, provider, upload_id="up1", video_id=None)

    assert video.status == "uploading"
    assert session.commits == 0


async def test_list_admin_videos_syncs_only_pending_videos_of_current_provider() -> None:
    pending = saved_video(id=1)
    ready = saved_video(id=2, status="ready")
    from_vimeo = saved_video(id=3, provider="vimeo", provider_upload_id="up3")
    session = FakeSession([pending, ready, from_vimeo])
    provider = FakeProvider(ProviderVideoState(status=VideoStatus.PROCESSING, video_id="as1"))

    videos = await service.list_admin_videos(session, provider)

    assert videos == [pending, ready, from_vimeo]
    assert provider.calls == [("get_state", "up1", None)]
    assert pending.status == VideoStatus.PROCESSING
    assert pending.provider_video_id == "as1"
    assert session.commits == 1
    assert session.refreshed == [pending]
    assert "ORDER BY videos.created_at DESC" in to_sql(session.queries[0])


async def test_list_admin_videos_still_lists_when_provider_fails(caplog: pytest.LogCaptureFixture) -> None:
    video = saved_video()
    session = FakeSession([video])
    provider = FakeProvider(error=VideoProviderError("Mux responded 500 to GET /video/v1/uploads/up1"))

    videos = await service.list_admin_videos(session, provider)

    assert videos == [video]
    assert video.status == "uploading"
    assert session.commits == 0
    assert caplog.record_tuples == [
        (
            "vimeo_backend.videos.service",
            logging.WARNING,
            "Could not sync video 7: Mux responded 500 to GET /video/v1/uploads/up1 (cause: None)",
        )
    ]


async def test_update_video_saves_changes_and_renames_in_provider() -> None:
    video = saved_video(title="Old", description="Text", provider_video_id="as1")
    session = FakeSession([video, *catalog_rows()])
    provider = FakeProvider()
    data = VideoUpdateIn(title="New", description=None, style_id=2, is_published=False)

    result = await service.update_video(session, provider, 7, data)

    assert result is video
    assert provider.calls == [("update_title", "as1", "New")]
    assert video.title == "New"
    assert video.description is None
    assert video.style_id == 2
    assert video.is_published is False
    assert session.commits == 1


@pytest.mark.parametrize(
    ("title", "provider_video_id"),
    [("Same", "as1"), ("New", None)],
)
async def test_update_video_skips_provider_when_not_needed(title: str, provider_video_id: str | None) -> None:
    video = saved_video(title="Same", provider_video_id=provider_video_id)
    session = FakeSession([video])
    provider = FakeProvider()

    await service.update_video(session, provider, 7, VideoUpdateIn(title=title))

    assert provider.calls == []
    assert video.title == title
    assert session.commits == 1


async def test_update_video_with_missing_catalog_item_changes_nothing() -> None:
    video = saved_video(title="Old", provider_video_id="as1")
    session = FakeSession([video])
    provider = FakeProvider()

    with pytest.raises(service.CatalogItemMissingError) as error:
        await service.update_video(session, provider, 7, VideoUpdateIn(title="New", artist_id=99))

    assert error.value.field == "artist_id"
    assert provider.calls == []
    assert video.title == "Old"
    assert session.commits == 0


async def test_update_video_of_missing_video_raises() -> None:
    with pytest.raises(service.VideoNotFoundError):
        await service.update_video(FakeSession([]), FakeProvider(), 99, VideoUpdateIn(title="New"))


async def test_delete_video_removes_it_from_provider_and_database() -> None:
    video = saved_video(provider_video_id="as1")
    session = FakeSession([video])
    provider = FakeProvider()

    await service.delete_video(session, provider, 7)

    assert provider.calls == [("delete", "as1")]
    assert session.deleted == [video]
    assert session.commits == 1


async def test_delete_video_looks_up_asset_created_from_upload() -> None:
    video = saved_video()
    session = FakeSession([video])
    provider = FakeProvider(ProviderVideoState(status=VideoStatus.PROCESSING, video_id="as1"))

    await service.delete_video(session, provider, 7)

    assert provider.calls == [("get_state", "up1", None), ("delete", "as1")]
    assert session.deleted == [video]


async def test_delete_video_without_asset_only_removes_database_row() -> None:
    video = saved_video()
    session = FakeSession([video])
    provider = FakeProvider(ProviderVideoState(status=VideoStatus.UPLOADING))

    await service.delete_video(session, provider, 7)

    assert provider.calls == [("get_state", "up1", None)]
    assert session.deleted == [video]


async def test_delete_video_keeps_row_when_provider_fails() -> None:
    video = saved_video(provider_video_id="as1")
    session = FakeSession([video])

    class FailingProvider(FakeProvider):
        async def delete(self, video_id: str) -> None:
            raise VideoProviderError

    with pytest.raises(VideoProviderError):
        await service.delete_video(session, FailingProvider(), 7)

    assert session.deleted == []
    assert session.commits == 0


async def test_delete_video_from_another_provider_raises() -> None:
    video = saved_video(provider="vimeo", provider_video_id="v1")
    session = FakeSession([video])
    provider = FakeProvider()

    with pytest.raises(service.ProviderMismatchError):
        await service.delete_video(session, provider, 7)

    assert provider.calls == []
    assert session.deleted == []


async def test_list_public_videos_filters_ready_published_and_selected_ids() -> None:
    session = FakeSession([])

    await service.list_public_videos(session, VideoFilters(artist_id=1, branding_id=4))

    sql = to_sql(session.queries[0])
    assert "videos.status = 'ready'" in sql
    assert "videos.is_published IS true" in sql
    assert "videos.artist_id = 1" in sql
    assert "videos.branding_id = 4" in sql
    assert "style_id =" not in sql
    assert "ORDER BY videos.created_at DESC" in sql


@pytest.mark.parametrize("changes", [{"status": "processing"}, {"is_published": False}])
async def test_get_public_video_hides_unavailable_videos(changes: dict[str, object]) -> None:
    session = FakeSession([saved_video(**{"status": "ready", "is_published": True} | changes)])

    with pytest.raises(service.VideoNotFoundError):
        await service.get_public_video(session, 7)


async def test_get_public_video_returns_ready_published_video() -> None:
    video = saved_video(status="ready", is_published=True)

    assert await service.get_public_video(FakeSession([video]), 7) is video
