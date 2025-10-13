from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TableNameMixin, TimestampMixin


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


class TargetType(str, Enum):
    PRODUCT = "product"
    LEADER = "leader"


class AlertType(str, Enum):
    STOCK_LOW = "stock_low"
    TIMEOUT = "timeout"
    CUSTOM = "custom"


class GroupEvent(TableNameMixin, TimestampMixin, Base):
    __tablename__ = "group_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    leader_id: Mapped[int] = mapped_column(ForeignKey("leaders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    required_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    current_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    limit_per_user: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[GroupStatus] = mapped_column(
        SAEnum(GroupStatus, name="group_status"), default=GroupStatus.PENDING, nullable=False
    )

    leader = relationship("Leader", backref="group_events")
    product = relationship("Product", backref="group_events")
    orders = relationship("Order", back_populates="event", cascade="all, delete-orphan")


class Order(TableNameMixin, TimestampMixin, Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("group_events.id", ondelete="CASCADE"), index=True)
    status: Mapped[OrderStatus] = mapped_column(
        SAEnum(OrderStatus, name="order_status"), default=OrderStatus.PENDING_GROUP, nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    pay_channel: Mapped[Optional[str]] = mapped_column(String(20))
    pay_reference: Mapped[Optional[str]] = mapped_column(String(64))

    event = relationship("GroupEvent", back_populates="orders")
    user = relationship("User", backref="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    pickup = relationship("Pickup", back_populates="order", uselist=False, cascade="all, delete-orphan")
    commission = relationship("Commission", back_populates="order", uselist=False, cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="order", cascade="all, delete-orphan")


class OrderItem(TableNameMixin, Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    order = relationship("Order", back_populates="items")
    product = relationship("Product")


class PickupPoint(TableNameMixin, Base):
    __tablename__ = "pickup_points"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    contact: Mapped[Optional[str]] = mapped_column(String(30))
    leader_id: Mapped[Optional[int]] = mapped_column(ForeignKey("leaders.id", ondelete="SET NULL"), index=True)

    leader = relationship("Leader", backref="pickup_points")
    pickups = relationship("Pickup", back_populates="pickup_point", cascade="all, delete-orphan")


class Pickup(TableNameMixin, TimestampMixin, Base):
    __tablename__ = "pickups"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True)
    qrcode: Mapped[str] = mapped_column(String(64), nullable=False)
    picked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    pickup_point_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("pickup_points.id", ondelete="SET NULL"), nullable=True
    )

    order = relationship("Order", back_populates="pickup")
    pickup_point = relationship("PickupPoint", back_populates="pickups")


class Commission(TableNameMixin, TimestampMixin, Base):
    __tablename__ = "commissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    leader_id: Mapped[int] = mapped_column(ForeignKey("leaders.id", ondelete="CASCADE"), index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    settled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    settled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    order = relationship("Order", back_populates="commission")
    leader = relationship("Leader", backref="commissions")


class Review(TableNameMixin, TimestampMixin, Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    target_type: Mapped[TargetType] = mapped_column(SAEnum(TargetType, name="review_target"), nullable=False)
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[Optional[str]] = mapped_column(String(500))

    order = relationship("Order", back_populates="reviews")


class Alert(TableNameMixin, TimestampMixin, Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"))
    type: Mapped[AlertType] = mapped_column(SAEnum(AlertType, name="alert_type"), nullable=False)
    message: Mapped[str] = mapped_column(String(255), nullable=False)
    handled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    handled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    product = relationship("Product", backref="alerts")


class AuditLog(TableNameMixin, Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    entity: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    actor = relationship("User", backref="audit_logs")
