from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.groupbuy import Commission, GroupEvent, Order, OrderStatus, Pickup, PickupPoint
from app.models.leader import Leader


class PickupError(Exception):
    pass


async def verify_pickup(session: AsyncSession, order_id: int, actor_id: int) -> Pickup:
    query = (
        select(Pickup)
        .options(
            selectinload(Pickup.order)
            .selectinload(Order.event)
            .selectinload(GroupEvent.leader)
            .selectinload(Leader.user),
            selectinload(Pickup.order).selectinload(Order.user),
        )
        .where(Pickup.order_id == order_id)
        .with_for_update()
    )
    result = await session.execute(query)
    pickup = result.scalar_one_or_none()
    if not pickup:
        raise PickupError("Pickup record not found")

    order = pickup.order
    if order is None or order.event is None:
        raise PickupError("Order information incomplete")

    leader = order.event.leader
    if not leader or leader.user_id != actor_id:
        raise PickupError("Permission denied")

    if order.status != OrderStatus.SUCCESS:
        raise PickupError("Order not ready for pickup")
    if pickup.picked_at:
        raise PickupError("Order already picked")

    pickup.picked_at = datetime.now(timezone.utc)
    order.status = OrderStatus.PICKED

    commission = Commission(
        leader_id=order.event.leader_id,
        order_id=order.id,
        amount=order.total_amount * Decimal("0.05"),
        settled=False,
    )
    session.add(commission)

    await session.flush()
    return pickup


async def list_pickup_points_by_leader(session: AsyncSession, leader_id: int) -> list[PickupPoint]:
    result = await session.execute(
        select(PickupPoint).where(PickupPoint.leader_id == leader_id).order_by(PickupPoint.id)
    )
    return list(result.scalars().all())


__all__ = ["verify_pickup", "PickupError", "list_pickup_points_by_leader"]
