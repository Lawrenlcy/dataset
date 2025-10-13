from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalog import Inventory, Product
from app.models.groupbuy import Alert, AlertType, GroupEvent, GroupStatus, Order, OrderStatus


async def check_inventory_alerts(*, session: AsyncSession) -> None:
    result = await session.execute(
        select(Inventory)
        .where(Inventory.stock < Inventory.low_threshold)
    )
    low_items = result.scalars().all()

    for inv in low_items:
        exists_query = select(Alert).where(
            Alert.product_id == inv.product_id,
            Alert.type == AlertType.STOCK_LOW,
            Alert.handled.is_(False),
        )
        existing = await session.execute(exists_query)
        if existing.scalar_one_or_none():
            continue

        alert = Alert(
            product_id=inv.product_id,
            type=AlertType.STOCK_LOW,
            message=f"库存低于阈值：{inv.stock}",
            handled=False,
        )
        session.add(alert)


async def close_expired_group_events(*, session: AsyncSession) -> None:
    now = datetime.now(timezone.utc)

    result = await session.execute(
        select(GroupEvent)
        .options(selectinload(GroupEvent.product).selectinload(Product.inventory))
        .where(
            GroupEvent.status == GroupStatus.PENDING,
            GroupEvent.end_at < now,
        )
    )

    events = result.scalars().all()

    for event in events:
        event.status = GroupStatus.EXPIRED

        orders_result = await session.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.event_id == event.id, Order.status == OrderStatus.PENDING)
        )
        orders = orders_result.scalars().all()

        total_released = 0
        for order in orders:
            order.status = OrderStatus.CANCELLED
            order_qty = sum(item.qty for item in order.items)
            total_released += order_qty

        if event.product and event.product.inventory:
            inv = event.product.inventory
            inv.locked_qty = max(inv.locked_qty - total_released, 0)

        event.current_qty = max(event.current_qty - total_released, 0)
