from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.groupbuy import Order, OrderStatus, Pickup


async def list_orders_by_user(session: AsyncSession, user_id: int) -> Sequence[Order]:
    query = (
        select(Order)
        .where(Order.user_id == user_id)
        .options(selectinload(Order.items), selectinload(Order.pickup).selectinload(Pickup.pickup_point))
        .order_by(Order.created_at.desc())
    )
    result = await session.execute(query)
    return result.scalars().all()


async def list_orders_by_status(session: AsyncSession, status: OrderStatus | None = None) -> Sequence[Order]:
    query = (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.pickup).selectinload(Pickup.pickup_point))
        .order_by(Order.created_at.desc())
    )
    if status:
        query = query.where(Order.status == status)
    result = await session.execute(query)
    return result.scalars().all()


async def list_orders_by_event(session: AsyncSession, event_id: int) -> Sequence[Order]:
    """Get all orders for a specific group event"""
    query = (
        select(Order)
        .where(Order.event_id == event_id)
        .options(selectinload(Order.items), selectinload(Order.pickup).selectinload(Pickup.pickup_point))
        .order_by(Order.created_at.desc())
    )
    result = await session.execute(query)
    return result.scalars().all()


__all__ = ["list_orders_by_user", "list_orders_by_status", "list_orders_by_event"]
