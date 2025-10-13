"""
定时任务服务：处理拼单失效清理等定时任务
"""
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.groupbuy import GroupEvent, GroupStatus, Order, OrderStatus
from app.models.catalog import Inventory


async def cleanup_expired_group_events(session: AsyncSession) -> dict:
    """
    清理过期的拼单活动
    - 将过期且未成团的活动标记为已失效
    - 取消相关订单并释放库存
    """
    now = datetime.now(timezone.utc)
    
    # 查找所有过期但仍处于待成团状态的活动
    query = select(GroupEvent).where(
        GroupEvent.status == GroupStatus.PENDING,
        GroupEvent.end_at < now
    )
    result = await session.execute(query)
    expired_events = result.scalars().all()
    
    cancelled_events = 0
    cancelled_orders = 0
    released_stock = 0
    
    for event in expired_events:
        # 标记活动为已失效
        event.status = GroupStatus.EXPIRED
        
        # 查找该活动下所有待成团的订单
        orders_query = select(Order).where(
            Order.event_id == event.id,
            Order.status.in_([OrderStatus.PENDING_PAYMENT, OrderStatus.PENDING_GROUP])
        )
        orders_result = await session.execute(orders_query)
        orders = orders_result.scalars().all()
        
        for order in orders:
            # 取消订单
            order.status = OrderStatus.CANCELLED
            cancelled_orders += 1
            
            # 计算需要释放的库存数量
            total_qty = sum(item.qty for item in order.items)
            
            # 释放库存
            if event.product and event.product.inventory:
                inventory = event.product.inventory
                inventory.locked_qty = max(inventory.locked_qty - total_qty, 0)
                released_stock += total_qty
        
        # 重置活动的当前数量
        event.current_qty = 0
        cancelled_events += 1
    
    await session.commit()
    
    return {
        "cancelled_events": cancelled_events,
        "cancelled_orders": cancelled_orders,
        "released_stock": released_stock,
        "timestamp": now.isoformat(),
    }


async def auto_update_group_success_orders(session: AsyncSession) -> dict:
    """
    自动将已成团活动下的待成团订单更新为已成团状态
    这是一个兜底机制，防止某些订单状态没有及时更新
    """
    query = select(GroupEvent).where(GroupEvent.status == GroupStatus.SUCCESS)
    result = await session.execute(query)
    success_events = result.scalars().all()
    
    updated_orders = 0
    
    for event in success_events:
        orders_query = select(Order).where(
            Order.event_id == event.id,
            Order.status == OrderStatus.PENDING_GROUP
        )
        orders_result = await session.execute(orders_query)
        orders = orders_result.scalars().all()
        
        for order in orders:
            order.status = OrderStatus.GROUP_SUCCESS
            updated_orders += 1
    
    await session.commit()
    
    return {
        "updated_orders": updated_orders,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


__all__ = ["cleanup_expired_group_events", "auto_update_group_success_orders"]
