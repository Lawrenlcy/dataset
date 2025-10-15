from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class PickupPointRead(BaseModel):
    id: int
    name: str
    address: str
    leader_id: Optional[int] = None
    contact_phone: Optional[str] = None

    class Config:
        from_attributes = True

    @classmethod
    def from_model(cls, pickup_point):
        """从模型创建schema，包含团长手机号"""
        contact_phone = None
        if pickup_point.leader and pickup_point.leader.user:
            contact_phone = pickup_point.leader.user.phone
        
        return cls(
            id=pickup_point.id,
            name=pickup_point.name,
            address=pickup_point.address,
            leader_id=pickup_point.leader_id,
            contact_phone=contact_phone
        )


class PickupPointCreate(BaseModel):
    name: str
    address: str


class PickupPointUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None


class PickupRead(BaseModel):
    order_id: int
    qrcode: str
    picked_at: Optional[datetime]
    pickup_point: Optional[PickupPointRead] = None

    class Config:
        from_attributes = True


class CommissionRead(BaseModel):
    order_id: int
    amount: Decimal
    settled: bool
    settled_at: Optional[datetime]

    class Config:
        from_attributes = True
