from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.groupbuy import Order, OrderStatus


async def sales_last_days(session: AsyncSession, days: int = 7):
    start_date = datetime.utcnow() - timedelta(days=days - 1)
    query = (
        select(
            func.date(Order.created_at).label("day"),
            func.count(Order.id).label("orders"),
            func.sum(Order.total_amount).label("amount"),
        )
        .where(
            Order.created_at >= start_date,
            Order.status.in_([OrderStatus.SUCCESS, OrderStatus.PICKED]),
        )
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at))
    )
    result = await session.execute(query)
    rows = result.all()
    return [
        {
            "date": row.day.isoformat() if hasattr(row.day, "isoformat") else str(row.day),
            "orders": int(row.orders or 0),
            "amount": float(row.amount or 0),
        }
        for row in rows
    ]


__all__ = ["sales_last_days"]
