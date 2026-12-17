import logging
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from vimeo_backend.auth import service
from vimeo_backend.auth.schemas import AdminOut
from vimeo_backend.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

JWKS_TIMEOUT_SECONDS = 5

bearer_scheme = HTTPBearer()

def create_jwks_client(settings: Settings) -> PyJWKClient:
    """Create the client that downloads (and caches) the Supabase Auth public keys."""
    return PyJWKClient(settings.supabase_jwks_url, timeout=JWKS_TIMEOUT_SECONDS)

def get_jwks_client(request: Request) -> PyJWKClient:
    return request.app.state.jwks_client

def require_admin(
        credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
        jwks_client: Annotated[PyJWKClient, Depends(get_jwks_client)],
        settings: Annotated[Settings, Depends(get_settings)],
) -> AdminOut:
    """Let the request through only with a valid access token of the administrator."""
    try:
        return service.verify_admin_token(credentials.credentials, jwks_client, settings)
    except service.InvalidAccessTokenError as error:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(error), headers={"WWW-Authenticate": "Bearer"}) from None
    except service.NotAdminError as error:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(error)) from None
    except service.AuthUnavailableError as error:
        logger.warning("Supabase Auth failed: %s (cause: %r)", error, error.__cause__)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from None


AdminDep = Annotated[AdminOut, Depends(require_admin)]