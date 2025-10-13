from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class PickupRead(BaseModel):
    order_id: int
    qrcode: str
    picked_at: Optional[datetime]

    class Config:
        from_attributes = True


class CommissionRead(BaseModel):
    order_id: int
    amount: Decimal
    settled: bool
    settled_at: Optional[datetime]

    class Config:
        from_attributes = True
