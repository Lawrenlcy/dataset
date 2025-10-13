from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from app.models.leader import LeaderStatus


class LeaderApplicationRequest(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    id_card: str = Field(min_length=6, max_length=32)
    bank_account: Optional[str] = Field(default=None, max_length=64)


class LeaderRead(BaseModel):
    id: int
    user_id: int
    name: str
    id_card: str
    bank_account: Optional[str]
    verified: bool
    status: LeaderStatus
    commission_rate: Decimal
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class LeaderReviewRequest(BaseModel):
    approved: bool


class LeaderCommissionUpdate(BaseModel):
    commission_rate: Decimal = Field(ge=0, le=1, description="Commission rate (0-1, e.g., 0.05 for 5%)")


__all__ = ["LeaderApplicationRequest", "LeaderRead", "LeaderReviewRequest", "LeaderCommissionUpdate"]
