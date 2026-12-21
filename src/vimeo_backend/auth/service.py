import jwt
from jwt import PyJWKClient
from jwt.exceptions import InvalidTokenError, PyJWKClientConnectionError, PyJWKClientError, PyJWKSetError

from vimeo_backend.auth.schemas import AdminOut
from vimeo_backend.core.config import Settings

SUPABASE_AUDIENCE = "authenticated"
ALLOWED_ALGORITHMS = ["ES256"]
REQUIRED_CLAIMS = ["exp", "iss", "aud", "sub"]


class AuthError(Exception):
    """Base error for admin authentication problems."""


class InvalidAccessTokenError(AuthError):
    """The token is missing, malformed, expired or not signed by our Supabase project."""


class NotAdminError(AuthError):
    """The token is valid, but it does not belong to the administrator."""


class MfaRequiredError(NotAdminError):
    """The administrator logged in without the required two-step verification."""


class AuthUnavailableError(AuthError):
    """The Supabase public keys could not be loaded."""


def verify_admin_token(token: str, jwks_client: PyJWKClient, settings: Settings) -> AdminOut:
    """Check a Supabase Auth access token and return the administrator it belongs to."""
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=ALLOWED_ALGORITHMS,
            audience=SUPABASE_AUDIENCE,
            issuer=settings.supabase_auth_url,
            options={"require": REQUIRED_CLAIMS},
        )
    except (PyJWKClientConnectionError, PyJWKSetError) as error:
        raise AuthUnavailableError("Could not load the Supabase Auth public keys") from error
    except (PyJWKClientError, InvalidTokenError) as error:
        raise InvalidAccessTokenError("Invalid or expired access token") from error

    if claims["sub"] != str(settings.admin_user_id):
        raise NotAdminError("Admin access required")
    aal = claims.get("aal", "aal1")
    if settings.admin_require_mfa and aal != "aal2":
        raise MfaRequiredError("Two-step verification required")
    return AdminOut(user_id=claims["sub"], aal=aal)
