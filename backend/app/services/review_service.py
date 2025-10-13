from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.groupbuy import GroupEvent, Order, OrderStatus, Review, TargetType


async def _get_order_for_review(session: AsyncSession, order_id: int, user_id: int) -> Order | None:
    query = (
        select(Order)
        .options(
            selectinload(Order.event).selectinload(GroupEvent.product),
            selectinload(Order.event).selectinload(GroupEvent.leader),
        )
        .where(Order.id == order_id, Order.user_id == user_id)
    )
    result = await session.execute(query)
    return result.scalar_one_or_none()


async def create_review(
    session: AsyncSession,
    *,
    user_id: int,
    order_id: int,
    target_type: TargetType,
    rating: int,
    content: str | None,
) -> Review:
    order = await _get_order_for_review(session, order_id, user_id)
    if not order:
        raise ValueError("Order not found")
    if order.status not in (OrderStatus.SUCCESS, OrderStatus.PICKED):
        raise ValueError("Order not eligible for review")

    existing_query = select(Review).where(
        Review.order_id == order_id,
        Review.target_type == target_type,
    )
    existing = await session.execute(existing_query)
    if existing.scalar_one_or_none():
        raise ValueError("Review already submitted")

    if not order.event:
        raise ValueError("Order missing event data")

    if target_type == TargetType.PRODUCT:
        target_id = order.event.product_id
    elif target_type == TargetType.LEADER:
        target_id = order.event.leader_id
    else:
        raise ValueError("Invalid target")

    if target_id is None:
        raise ValueError("Target not available")

    review = Review(
        order_id=order.id,
        target_type=target_type,
        target_id=target_id,
        rating=rating,
        content=content,
    )
    session.add(review)
    await session.flush()
    await session.refresh(review)
    return review


async def list_reviews_by_product(session: AsyncSession, product_id: int) -> Sequence[Review]:
    query = select(Review).where(
        Review.target_type == TargetType.PRODUCT,
        Review.target_id == product_id,
    ).order_by(Review.created_at.desc())
    result = await session.execute(query)
    return result.scalars().all()


async def list_reviews_by_leader(session: AsyncSession, leader_id: int) -> Sequence[Review]:
    query = select(Review).where(
        Review.target_type == TargetType.LEADER,
        Review.target_id == leader_id,
    ).order_by(Review.created_at.desc())
    result = await session.execute(query)
    return result.scalars().all()


__all__ = [
    "create_review",
    "list_reviews_by_product",
    "list_reviews_by_leader",
]
