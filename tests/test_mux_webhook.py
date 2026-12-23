import hashlib
import hmac

import pytest
from pydantic import SecretStr

from vimeo_backend.videos.providers.mux_webhook import (
    InvalidWebhookSignatureError,
    WebhookNotConfiguredError,
    extract_video_ids,
    verify_signature,
)

SECRET_VALUE = "test-webhook-secret"
SECRET = SecretStr(SECRET_VALUE)
BODY = b'{"type": "video.asset.ready"}'
NOW = 1_800_000_000


def sign(body: bytes, timestamp: int, secret: str = SECRET_VALUE) -> str:
    return hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


def test_valid_signature_is_accepted() -> None:
    header = f"t={NOW},v1={sign(BODY, NOW)}"

    verify_signature(BODY, header, SECRET, now=NOW)


def test_any_valid_v1_signature_is_accepted() -> None:
    header = f"t={NOW},v1=0000,v1={sign(BODY, NOW)}"

    verify_signature(BODY, header, SECRET, now=NOW)


@pytest.mark.parametrize(
    "header",
    [
        None,
        "",
        f"v1={sign(BODY, NOW)}",
        f"t={NOW}",
        f"t=abc,v1={sign(BODY, NOW)}",
        f"t={NOW},v1={sign(BODY, NOW, secret='another-secret')}",
        f"t={NOW},v1={sign(b'{}', NOW)}",
        f"t={NOW},v1=ñ",
    ],
)
def test_invalid_signature_is_rejected(header: str | None) -> None:
    with pytest.raises(InvalidWebhookSignatureError):
        verify_signature(BODY, header, SECRET, now=NOW)


@pytest.mark.parametrize("age_seconds", [301, -301])
def test_signature_outside_tolerance_is_rejected(age_seconds: int) -> None:
    timestamp = NOW - age_seconds
    header = f"t={timestamp},v1={sign(BODY, timestamp)}"

    with pytest.raises(InvalidWebhookSignatureError):
        verify_signature(BODY, header, SECRET, now=NOW)


@pytest.mark.parametrize("secret", [None, SecretStr("")])
def test_missing_or_empty_secret_is_not_configured(secret: SecretStr | None) -> None:
    header = f"t={NOW},v1={sign(BODY, NOW, secret='')}"

    with pytest.raises(WebhookNotConfiguredError):
        verify_signature(BODY, header, secret, now=NOW)


@pytest.mark.parametrize("event_type", ["video.asset.created", "video.asset.ready", "video.asset.deleted"])
def test_asset_event_returns_upload_and_asset_ids(event_type: str) -> None:
    event = {"type": event_type, "data": {"id": "asset1", "upload_id": "up1"}}

    assert extract_video_ids(event) == ("up1", "asset1")


@pytest.mark.parametrize("event_type", ["video.upload.asset_created", "video.upload.errored"])
def test_upload_event_returns_upload_and_asset_ids(event_type: str) -> None:
    event = {"type": event_type, "data": {"id": "up1", "asset_id": "asset1"}}

    assert extract_video_ids(event) == ("up1", "asset1")


def test_missing_or_invalid_ids_become_none() -> None:
    event = {"type": "video.upload.cancelled", "data": {"id": "up1", "asset_id": 5}}

    assert extract_video_ids(event) == ("up1", None)


@pytest.mark.parametrize(
    "event",
    [
        {"type": "video.asset.track.ready", "data": {"id": "track1"}},
        {"type": "video.asset.ready"},
        {"type": "video.asset.ready", "data": "asset1"},
        ["video.asset.ready"],
    ],
)
def test_other_events_are_ignored(event: object) -> None:
    assert extract_video_ids(event) is None
