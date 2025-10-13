"""
推荐系统服务
基于用户历史订单的简单协同过滤推荐
"""
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.groupbuy import Order, OrderItem, OrderStatus
from app.models.catalog import Product, ProductStatus


async def get_user_purchase_history(session: AsyncSession, user_id: int) -> set[int]:
    """获取用户购买过的商品ID列表"""
    query = (
        select(OrderItem.product_id)
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.user_id == user_id,
            Order.status.in_([
                OrderStatus.GROUP_SUCCESS,
                OrderStatus.PENDING_PICKUP,
                OrderStatus.PICKED,
                OrderStatus.COMPLETED
            ])
        )
        .distinct()
    )
    result = await session.execute(query)
    return set(row[0] for row in result)


async def recommend_by_category(
    session: AsyncSession,
    user_id: int,
    limit: int = 10
) -> list[Product]:
    """
    基于分类的推荐：
    1. 找出用户购买最多的分类
    2. 推荐该分类下用户未购买的商品
    """
    # 获取用户购买过的商品
    purchased_ids = await get_user_purchase_history(session, user_id)
    
    # 找出用户购买最多的分类
    category_query = (
        select(
            Product.category_id,
            func.count(OrderItem.id).label("count")
        )
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.user_id == user_id,
            Order.status.in_([
                OrderStatus.GROUP_SUCCESS,
                OrderStatus.PENDING_PICKUP,
                OrderStatus.PICKED,
                OrderStatus.COMPLETED
            ]),
            Product.category_id.isnot(None)
        )
        .group_by(Product.category_id)
        .order_by(func.count(OrderItem.id).desc())
        .limit(3)  # 取前3个最喜欢的分类
    )
    
    category_result = await session.execute(category_query)
    favorite_categories = [row[0] for row in category_result]
    
    if not favorite_categories:
        # 如果没有购买记录，返回热门商品
        return await get_popular_products(session, limit)
    
    # 推荐这些分类下的商品（排除已购买的）
    recommend_query = (
        select(Product)
        .where(
            Product.category_id.in_(favorite_categories),
            Product.id.notin_(purchased_ids) if purchased_ids else True,
            Product.status == ProductStatus.ON
        )
        .order_by(Product.id.desc())
        .limit(limit)
    )
    
    result = await session.execute(recommend_query)
    return list(result.scalars().all())


async def get_popular_products(
    session: AsyncSession,
    limit: int = 10
) -> list[Product]:
    """
    获取热门商品（按销量排序）
    """
    query = (
        select(
            Product,
            func.sum(OrderItem.qty).label("total_sold")
        )
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.status.in_([
                OrderStatus.GROUP_SUCCESS,
                OrderStatus.PENDING_PICKUP,
                OrderStatus.PICKED,
                OrderStatus.COMPLETED
            ]),
            Product.status == ProductStatus.ON
        )
        .group_by(Product.id)
        .order_by(func.sum(OrderItem.qty).desc())
        .limit(limit)
    )
    
    result = await session.execute(query)
    return [row[0] for row in result]


async def recommend_for_you(
    session: AsyncSession,
    user_id: int | None = None,
    limit: int = 10
) -> list[dict]:
    """
    为用户生成个性化推荐
    如果有用户ID，基于其购买历史；否则返回热门商品
    """
    if user_id:
        products = await recommend_by_category(session, user_id, limit)
        if not products:
            # 如果基于分类推荐不到，返回热门商品
            products = await get_popular_products(session, limit)
    else:
        # 未登录用户返回热门商品
        products = await get_popular_products(session, limit)
    
    return [
        {
            "id": p.id,
            "name": p.name,
            "price": float(p.price),
            "group_price": float(p.group_price),
            "category_id": p.category_id,
            "cover_url": p.cover_url,
        }
        for p in products
    ]


__all__ = [
    "recommend_by_category",
    "get_popular_products",
    "recommend_for_you",
]
