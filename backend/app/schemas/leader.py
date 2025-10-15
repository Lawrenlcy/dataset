from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from app.models.leader import LeaderStatus


class UserBasic(BaseModel):
    """用户基本信息"""
    phone: str
    nickname: Optional[str]
    
    class Config:
        from_attributes = True


class LeaderApplicationRequest(BaseModel):
    """团长注册申请（简化版）"""
    name: str = Field(min_length=2, max_length=50, description="团长姓名")
    id_card: Optional[str] = Field(default="000000000000000000", max_length=32, description="身份证号（可后续完善）")
    bank_account: Optional[str] = Field(default=None, max_length=64, description="银行账号（可后续完善）")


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
    user: Optional[UserBasic] = None

    class Config:
        from_attributes = True

class LeaderReviewRequest(BaseModel):
    approved: bool


class LeaderCommissionUpdate(BaseModel):
    commission_rate: Decimal = Field(ge=0, le=1, description="Commission rate (0-1, e.g., 0.05 for 5%)")


__all__ = ["LeaderApplicationRequest", "LeaderRead", "LeaderReviewRequest", "LeaderCommissionUpdate"]
