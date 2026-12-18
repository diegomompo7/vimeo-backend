from fastapi import APIRouter

from vimeo_backend.auth.dependencies import AdminDep
from vimeo_backend.auth.schemas import AdminOut

router = APIRouter(prefix="/admin", tags=["Admin Auth"])


@router.get("/me")
def read_current_admin(admin: AdminDep) -> AdminOut:
    """Return the administrator of the access token (useful to check that a login works)."""
    return admin
