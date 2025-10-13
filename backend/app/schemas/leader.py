from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class LeaderApplicationRequest(BaseModel):
    id_card: str = Field(min_length=6, max_length=32)
    bank_account: Optional[str] = Field(default=None, max_length=64)


class LeaderRead(BaseModel):
    id: int
    user_id: int
    id_card: str
    bank_account: Optional[str]
    verified: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


__all__ = ["LeaderApplicationRequest", "LeaderRead"]
