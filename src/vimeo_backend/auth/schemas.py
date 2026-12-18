from uuid import UUID

from pydantic import BaseModel


class AdminOut(BaseModel):
    user_id: UUID
    aal: str
