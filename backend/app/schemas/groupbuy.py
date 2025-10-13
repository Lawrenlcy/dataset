from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.catalog import ProductRead
from app.schemas.logistics import PickupRead


class GroupStatus(str, Enum):
    PENDING = "待成团"
    SUCCESS = "已成团"
    EXPIRED = "已失效"


class OrderStatus(str, Enum):
    PENDING_PAYMENT = "待支付"
    PENDING_GROUP = "待成团"
    GROUP_SUCCESS = "已成团"
    PENDING_PICKUP = "待取件"
    PICKED = "已取件"
    COMPLETED = "交易成功"
    CANCELLED = "已取消"


class GroupEventRead(BaseModel):
    id: int
    product_id: int
    leader_id: int
    required_qty: int
    current_qty: int
    limit_per_user: int
    start_at: datetime
    end_at: datetime
    status: GroupStatus

    class Config:
        from_attributes = True


class OrderItemRead(BaseModel):
    product_id: int
    qty: int
    unit_price: Decimal
    subtotal: Decimal

    class Config:
        from_attributes = True


class OrderRead(BaseModel):
    id: int
    event_id: int
    user_id: int
    status: OrderStatus
    total_amount: Decimal
    items: list[OrderItemRead]
    pickup: Optional[PickupRead] = None
    pay_channel: Optional[str] = None
    pay_reference: Optional[str] = None

    class Config:
        from_attributes = True


class LeaderBrief(BaseModel):
    id: int
    nickname: Optional[str] = None

    class Config:
        from_attributes = True


class GroupEventListItem(BaseModel):
    id: int
    required_qty: int
    current_qty: int
    limit_per_user: int
    status: GroupStatus
    start_at: datetime
    end_at: datetime
    product: ProductRead
    leader: LeaderBrief

    class Config:
        from_attributes = True


class GroupEventDetail(GroupEventListItem):
    remaining_qty: int


class JoinGroupRequest(BaseModel):
    qty: int = Field(gt=0)
    pickup_point_id: Optional[int] = None


class JoinGroupResponse(BaseModel):
    order: OrderRead


class GroupEventCreate(BaseModel):
    product_id: int
    required_qty: int = Field(gt=0)
    limit_per_user: int = Field(gt=0)
    start_at: datetime
    end_at: datetime
    leader_id: Optional[int] = None


class PayOrderRequest(BaseModel):
    channel: Optional[str] = Field(default="balance")
    reference: Optional[str] = None


class PickupConfirmRequest(BaseModel):
    qrcode: str = Field(min_length=1)
