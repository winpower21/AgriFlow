from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class InviteResponse(BaseModel):
    id: int
    code: str
    created_by_id: int
    expires_at: datetime
    used_at: Optional[datetime]
    used_by_id: Optional[int]
    is_active: bool
    created_at: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)
