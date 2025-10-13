from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class PickupPointRead(BaseModel):
    id: int
    name: str
    address: str
    contact: Optional[str] = None
    leader_id: Optional[int] = None

    class Config:
        from_attributes = True


class PickupPointCreate(BaseModel):
    name: str
    address: str
    contact: Optional[str] = None


class PickupPointUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    contact: Optional[str] = None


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
