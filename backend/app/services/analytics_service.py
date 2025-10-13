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


async def get_top_selling_products(session: AsyncSession, days: int = 7, limit: int = 10) -> list[dict]:
    """
    获取最畅销商品榜单
    返回最近N天销量最高的商品
    """
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import func, desc
    from app.models.groupbuy import Order, OrderItem, OrderStatus
    from app.models.catalog import Product
    
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    
    query = (
        select(
            Product.id,
            Product.name,
            func.sum(OrderItem.qty).label("total_sold"),
            func.count(Order.id.distinct()).label("order_count"),
            func.sum(OrderItem.subtotal).label("total_revenue"),
        )
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.created_at >= start_date,
            Order.status.in_([
                OrderStatus.GROUP_SUCCESS,
                OrderStatus.PENDING_PICKUP,
                OrderStatus.PICKED,
                OrderStatus.COMPLETED
            ])
        )
        .group_by(Product.id, Product.name)
        .order_by(desc("total_sold"))
        .limit(limit)
    )
    
    result = await session.execute(query)
    return [
        {
            "product_id": row.id,
            "product_name": row.name,
            "total_sold": int(row.total_sold),
            "order_count": int(row.order_count),
            "total_revenue": float(row.total_revenue),
        }
        for row in result
    ]


async def get_category_sales(session: AsyncSession, days: int = 7) -> list[dict]:
    """
    按分类统计销量
    """
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import func
    from app.models.groupbuy import Order, OrderItem, OrderStatus
    from app.models.catalog import Product, Category
    
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    
    query = (
        select(
            Category.id,
            Category.name,
            func.sum(OrderItem.qty).label("total_sold"),
            func.sum(OrderItem.subtotal).label("total_revenue"),
        )
        .join(Product, Product.category_id == Category.id)
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.created_at >= start_date,
            Order.status.in_([
                OrderStatus.GROUP_SUCCESS,
                OrderStatus.PENDING_PICKUP,
                OrderStatus.PICKED,
                OrderStatus.COMPLETED
            ])
        )
        .group_by(Category.id, Category.name)
        .order_by(func.sum(OrderItem.qty).desc())
    )
    
    result = await session.execute(query)
    return [
        {
            "category_id": row.id,
            "category_name": row.name,
            "total_sold": int(row.total_sold) if row.total_sold else 0,
            "total_revenue": float(row.total_revenue) if row.total_revenue else 0,
        }
        for row in result
    ]


async def get_sales_trend(session: AsyncSession, days: int = 7) -> list[dict]:
    """
    获取销售趋势（按天统计）
    """
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import func, cast, Date
    from app.models.groupbuy import Order, OrderStatus
    
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    
    query = (
        select(
            cast(Order.created_at, Date).label("date"),
            func.count(Order.id).label("order_count"),
            func.sum(Order.total_amount).label("total_revenue"),
        )
        .where(
            Order.created_at >= start_date,
            Order.status.in_([
                OrderStatus.GROUP_SUCCESS,
                OrderStatus.PENDING_PICKUP,
                OrderStatus.PICKED,
                OrderStatus.COMPLETED
            ])
        )
        .group_by(cast(Order.created_at, Date))
        .order_by(cast(Order.created_at, Date))
    )
    
    result = await session.execute(query)
    return [
        {
            "date": row.date.isoformat(),
            "order_count": int(row.order_count),
            "total_revenue": float(row.total_revenue) if row.total_revenue else 0,
        }
        for row in result
    ]


__all__ = [
    "sales_last_days",
    "get_top_selling_products",
    "get_category_sales",
    "get_sales_trend",
]
