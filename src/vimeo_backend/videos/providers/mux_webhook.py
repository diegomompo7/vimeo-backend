import hashlib
import hmac
import time
from typing import Any

from pydantic import SecretStr

SIGNATURE_TOLERANCE_SECONDS = 300
ASSET_EVENTS = {"video.asset.created", "video.asset.ready", "video.asset.errored", "video.asset.deleted"}
UPLOAD_EVENTS = {"video.upload.asset_created", "video.upload.errored", "video.upload.cancelled"}


class WebhookNotConfiguredError(Exception):
    """The webhook secret is missing or empty, so no signature can be trusted."""


class InvalidWebhookSignatureError(Exception):
    """The Mux-Signature header is missing, malformed, too old or does not match."""


def verify_signature(body: bytes, header: str | None, secret: SecretStr | None, now: float | None = None) -> None:
    """Raise unless the Mux-Signature header is valid for this body and webhook secret."""
    if secret is None or not secret.get_secret_value():
        raise WebhookNotConfiguredError
    if not _signature_matches(body, header, secret.get_secret_value(), now):
        raise InvalidWebhookSignatureError


def _signature_matches(body: bytes, header: str | None, secret: str, now: float | None) -> bool:
    """Check the Mux-Signature header: an HMAC-SHA256 of "<timestamp>.<raw body>" made with the webhook secret."""
    if not header:
        return False

    timestamp = ""
    signatures: list[str] = []
    for part in header.split(","):
        key, _, value = part.strip().partition("=")
        if key == "t":
            timestamp = value
        elif key == "v1":
            signatures.append(value)
    if not (timestamp.isascii() and timestamp.isdigit()) or not signatures:
        return False

    current_time = time.time() if now is None else now
    if abs(current_time - int(timestamp)) > SIGNATURE_TOLERANCE_SECONDS:
        return False

    expected = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected.encode(), signature.encode()) for signature in signatures)


def extract_video_ids(event: Any) -> tuple[str | None, str | None] | None:
    """Return (upload id, asset id) of the video an event is about, or None if the event does not matter to us."""
    if not isinstance(event, dict) or not isinstance(event.get("data"), dict):
        return None
    data = event["data"]
    if event.get("type") in ASSET_EVENTS:
        return _text_or_none(data.get("upload_id")), _text_or_none(data.get("id"))
    if event.get("type") in UPLOAD_EVENTS:
        return _text_or_none(data.get("id")), _text_or_none(data.get("asset_id"))
    return None


def _text_or_none(value: object) -> str | None:
    return value if isinstance(value, str) and value else None
