from decimal import Decimal
from collections.abc import Sequence
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalog import Category, Inventory, Product, ProductStatus


async def list_categories(session: AsyncSession) -> Sequence[Category]:
    result = await session.execute(select(Category).where(Category.is_active.is_(True)).order_by(Category.sort))
    return result.scalars().all()


async def list_products(session: AsyncSession) -> Sequence[Product]:
    result = await session.execute(select(Product).where(Product.status == ProductStatus.ON))
    return result.scalars().all()


async def get_inventory_snapshot(session: AsyncSession, product_ids: list[int]) -> Sequence[Inventory]:
    if not product_ids:
        return []
    result = await session.execute(select(Inventory).where(Inventory.product_id.in_(product_ids)))
    return result.scalars().all()


async def create_category(
    session: AsyncSession,
    *,
    name: str,
    parent_id: Optional[int] = None,
    sort: int = 0,
    is_active: bool = True,
) -> Category:
    category = Category(name=name, parent_id=parent_id, sort=sort, is_active=is_active)
    session.add(category)
    await session.flush()
    await session.refresh(category)
    return category


async def update_category(
    session: AsyncSession,
    category_id: int,
    *,
    name: Optional[str] = None,
    parent_id: Optional[int] = None,
    sort: Optional[int] = None,
    is_active: Optional[bool] = None,
) -> Category:
    result = await session.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise ValueError("Category not found")
    if name is not None:
        category.name = name
    if parent_id is not None:
        category.parent_id = parent_id
    if sort is not None:
        category.sort = sort
    if is_active is not None:
        category.is_active = is_active
    await session.flush()
    await session.refresh(category)
    return category


async def create_product(
    session: AsyncSession,
    *,
    name: str,
    category_id: Optional[int],
    leader_id: Optional[int] = None,
    cover_url: Optional[str],
    price: Decimal,
    group_price: Decimal,
    status: ProductStatus,
    stock: int,
    low_threshold: int,
) -> Product:
    product = Product(
        name=name,
        category_id=category_id,
        leader_id=leader_id,
        cover_url=cover_url,
        price=price,
        group_price=group_price,
        status=status,
    )
    session.add(product)
    await session.flush()

    inventory = Inventory(
        product_id=product.id,
        stock=stock,
        low_threshold=low_threshold,
    )
    session.add(inventory)

    await session.flush()
    await session.refresh(product)
    await session.refresh(product, attribute_names=["inventory"])
    return product


async def update_product(
    session: AsyncSession,
    product_id: int,
    *,
    name: Optional[str] = None,
    category_id: Optional[int] = None,
    leader_id: Optional[int] = None,
    cover_url: Optional[str] = None,
    price: Optional[Decimal] = None,
    group_price: Optional[Decimal] = None,
    status: Optional[ProductStatus] = None,
    stock: Optional[int] = None,
    low_threshold: Optional[int] = None,
) -> Product:
    result = await session.execute(
        select(Product).options(selectinload(Product.inventory)).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise ValueError("Product not found")
    if name is not None:
        product.name = name
    if category_id is not None:
        product.category_id = category_id
    if leader_id is not None:
        product.leader_id = leader_id
    if cover_url is not None:
        product.cover_url = cover_url
    if price is not None:
        product.price = price
    if group_price is not None:
        product.group_price = group_price
    if status is not None:
        product.status = status

    if product.inventory is None and (stock is not None or low_threshold is not None):
        inventory = Inventory(
            product_id=product.id,
            stock=stock or 0,
            low_threshold=low_threshold or 0,
        )
        session.add(inventory)
    else:
        if stock is not None:
            product.inventory.stock = stock
        if low_threshold is not None:
            product.inventory.low_threshold = low_threshold

    await session.flush()
    await session.refresh(product, attribute_names=["inventory"])
    return product


__all__ = [
    "list_categories",
    "list_products",
    "get_inventory_snapshot",
    "create_category",
    "update_category",
    "create_product",
    "update_product",
]
