import time
from collections.abc import Callable, Iterator
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from jwt import PyJWKClient
from jwt.algorithms import ECAlgorithm
from jwt.exceptions import PyJWKClientConnectionError

from vimeo_backend.auth.dependencies import create_jwks_client, get_jwks_client, require_admin
from vimeo_backend.core.config import Settings, get_settings
from vimeo_backend.main import app

MakeSettings = Callable[..., Settings]

KEY_ID = "test-key"
ADMIN_ID = "3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f"
ISSUER = "https://test-project.supabase.co/auth/v1"
OTHER_USER_ID = "9b2e7c4a-1d3f-4e5a-8b6c-7d8e9f0a1b2c"

PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())

ADMIN_ROUTES = [
    pytest.param(method.upper(), path, id=f"{method.upper()} {path}")
    for path, operations in app.openapi()["paths"].items()
    if path.startswith("/admin")
    for method in operations
]


class FakeJWKClient(PyJWKClient):
    """JWKS client that returns our test public key instead of calling Supabase."""

    def __init__(self) -> None:
        super().__init__("https://test-project.supabase.co/auth/v1/.well-known/jwks.json")

    def fetch_data(self) -> dict[str, Any]:
        public_jwk = ECAlgorithm.to_jwk(PRIVATE_KEY.public_key(), as_dict=True)
        return {"keys": [{**public_jwk, "kid": KEY_ID, "alg": "ES256", "use": "sig"}]}


class BrokenJWKClient(FakeJWKClient):
    """JWKS client that behaves as if Supabase could not be reached."""

    def fetch_data(self) -> dict[str, Any]:
        raise PyJWKClientConnectionError("connection refused")


def make_token(*, key: Any = PRIVATE_KEY, algorithm: str = "ES256", kid: str = KEY_ID, **overrides: Any) -> str:
    claims = {
        "sub": ADMIN_ID,
        "iss": ISSUER,
        "aud": "authenticated",
        "role": "authenticated",
        "aal": "aal2",
        "exp": int(time.time()) + 3600,
        **overrides,
    }
    claims = {name: value for name, value in claims.items() if value is not None}
    return jwt.encode(claims, key, algorithm=algorithm, headers={"kid": kid})


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_client(client: TestClient, make_settings: MakeSettings) -> Iterator[TestClient]:
    app.dependency_overrides[get_settings] = lambda: make_settings()
    app.dependency_overrides[get_jwks_client] = FakeJWKClient
    del app.dependency_overrides[require_admin]
    yield client


def test_admin_token_is_accepted(auth_client: TestClient) -> None:
    response = auth_client.get("/admin/me", headers=auth_header(make_token()))

    assert response.status_code == 200
    assert response.json() == {"user_id": ADMIN_ID, "aal": "aal2"}


def test_missing_token_is_rejected(auth_client: TestClient) -> None:
    response = auth_client.get("/admin/me")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "token",
    [
        pytest.param("not-a-token", id="malformed"),
        pytest.param(make_token(exp=int(time.time()) - 60), id="expired"),
        pytest.param(make_token(exp=None), id="without-expiry"),
        pytest.param(make_token(iss="https://other-project.supabase.co/auth/v1"), id="other-issuer"),
        pytest.param(make_token(aud="anon"), id="other-audience"),
        pytest.param(make_token(key=OTHER_PRIVATE_KEY), id="wrong-signature"),
        pytest.param(make_token(kid="unknown-key"), id="unknown-key-id"),
        pytest.param(make_token(key="legacy-shared-secret-of-32-bytes!", algorithm="HS256"), id="hs256"),
    ],
)
def test_invalid_token_is_rejected(auth_client: TestClient, token: str) -> None:
    response = auth_client.get("/admin/me", headers=auth_header(token))

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or expired access token"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_token_of_another_user_is_forbidden(auth_client: TestClient) -> None:
    response = auth_client.get("/admin/me", headers=auth_header(make_token(sub=OTHER_USER_ID)))

    assert response.status_code == 403
    assert response.json() == {"detail": "Admin access required"}


@pytest.mark.parametrize("aal", [pytest.param("aal1", id="password-only"), pytest.param(None, id="without-aal")])
def test_mfa_is_required_by_default(auth_client: TestClient, aal: str | None) -> None:
    response = auth_client.get("/admin/me", headers=auth_header(make_token(aal=aal)))

    assert response.status_code == 403
    assert response.json() == {"detail": "Two-step verification required"}


def test_password_only_login_is_accepted_when_mfa_disabled(
    auth_client: TestClient, make_settings: MakeSettings
) -> None:
    app.dependency_overrides[get_settings] = lambda: make_settings(admin_require_mfa=False)

    response = auth_client.get("/admin/me", headers=auth_header(make_token(aal="aal1")))

    assert response.status_code == 200
    assert response.json()["aal"] == "aal1"


def test_unreachable_supabase_returns_503(auth_client: TestClient) -> None:
    app.dependency_overrides[get_jwks_client] = BrokenJWKClient

    response = auth_client.get("/admin/me", headers=auth_header(make_token()))

    assert response.status_code == 503
    assert response.json() == {"detail": "Could not load the Supabase Auth public keys"}


def test_jwks_client_uses_project_keys_url(make_settings: MakeSettings) -> None:
    jwks_client = create_jwks_client(make_settings())

    assert jwks_client.uri == "https://test-project.supabase.co/auth/v1/.well-known/jwks.json"


def test_admin_routes_are_collected() -> None:
    assert len(ADMIN_ROUTES) >= 10


@pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES)
def test_admin_routes_require_token(auth_client: TestClient, method: str, path: str) -> None:
    response = auth_client.request(method, path)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES)
def test_admin_routes_reject_other_users(auth_client: TestClient, method: str, path: str) -> None:
    response = auth_client.request(method, path, headers=auth_header(make_token(sub=OTHER_USER_ID)))

    assert response.status_code == 403
    assert response.json() == {"detail": "Admin access required"}
