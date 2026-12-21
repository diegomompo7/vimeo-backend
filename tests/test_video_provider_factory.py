from collections.abc import Callable

import pytest

from vimeo_backend.core.config import Settings
from vimeo_backend.videos.providers.factory import open_video_provider
from vimeo_backend.videos.providers.mux import MuxProvider

pytestmark = pytest.mark.anyio

MakeSettings = Callable[..., Settings]


async def test_open_video_provider_creates_mux_provider(make_settings: MakeSettings) -> None:
    settings = make_settings(mux_token_id="id", mux_token_secret="secret")

    async with open_video_provider(settings) as provider:
        assert isinstance(provider, MuxProvider)
        assert provider.name == "mux"


@pytest.mark.parametrize(("token_id", "token_secret"), [(None, "secret"), ("id", None), ("", "")])
async def test_open_video_provider_requires_mux_tokens(
    make_settings: MakeSettings, token_id: str | None, token_secret: str | None
) -> None:
    settings = make_settings(mux_token_id=token_id, mux_token_secret=token_secret)

    with pytest.raises(RuntimeError, match="MUX_TOKEN_ID"):
        async with open_video_provider(settings):
            pass
