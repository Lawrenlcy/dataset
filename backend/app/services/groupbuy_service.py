from datetime import datetime
from collections.abc import Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalog import Product, ProductStatus
from app.models.groupbuy import GroupEvent, GroupStatus
from app.models.leader import Leader


def _base_event_query() -> Select[
    tuple[GroupEvent]
]:
    return (
        select(GroupEvent)
        .options(
            selectinload(GroupEvent.product),
            selectinload(GroupEvent.leader).selectinload(Leader.user),
        )
        # 使用随机排序，避免总是同一个团长的活动靠前
        .order_by(func.random())
    )


async def list_active_group_events(
    session: AsyncSession, 
    leader_id: int | None = None
) -> Sequence[GroupEvent]:
    """列出所有活跃的拼团活动（待成团和已成团）"""
    query = _base_event_query().where(
        GroupEvent.status.in_([GroupStatus.PENDING, GroupStatus.SUCCESS]),  # 包含待成团和已成团
        GroupEvent.end_at >= func.now(),
    )
    
    # 如果指定了团长ID，只返回该团长的活动
    if leader_id is not None:
        query = query.where(GroupEvent.leader_id == leader_id)
    
    result = await session.execute(query)
    return result.scalars().all()


async def get_group_event_by_id(session: AsyncSession, event_id: int) -> GroupEvent | None:
    query = _base_event_query().where(GroupEvent.id == event_id)
    result = await session.execute(query)
    return result.scalar_one_or_none()


async def create_group_event(
    session: AsyncSession,
    *,
    leader_id: int,
    product_id: int,
    required_qty: int,
    limit_per_user: int,
    start_at: datetime,
    end_at: datetime,
) -> GroupEvent:
    leader_result = await session.execute(select(Leader).where(Leader.id == leader_id))
    leader = leader_result.scalar_one_or_none()
    if not leader or not leader.verified:
        raise ValueError("Leader not verified")

    product_result = await session.execute(select(Product).where(Product.id == product_id))
    product = product_result.scalar_one_or_none()
    if not product or product.status != ProductStatus.ON:
        raise ValueError("Product unavailable")

    if start_at >= end_at:
        raise ValueError("Invalid time range")

    event = GroupEvent(
        leader_id=leader_id,
        product_id=product_id,
        required_qty=required_qty,
        current_qty=0,
        limit_per_user=limit_per_user,
        start_at=start_at,
        end_at=end_at,
        status=GroupStatus.PENDING,
    )
    session.add(event)
    await session.commit()
    
    # ✅ 重新查询并预加载关系，避免lazy loading
    result = await session.execute(
        select(GroupEvent)
        .where(GroupEvent.id == event.id)
        .options(
            selectinload(GroupEvent.product),
            selectinload(GroupEvent.leader).selectinload(Leader.user)
        )
    )
    return result.scalar_one()


__all__ = ["list_active_group_events", "get_group_event_by_id", "create_group_event"]
