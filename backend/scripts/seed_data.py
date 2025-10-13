"""
Seed the database with demo data.

Usage:
    python scripts/seed_data.py --users 100 --products 80
"""

from __future__ import annotations

import argparse
import asyncio
import os
import random
import sys
from datetime import datetime, timedelta, timezone

from faker import Faker
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

CURRENT_DIR = os.path.dirname(__file__)
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.core.security import get_password_hash  # noqa: E402
from app.db.session import async_session_factory  # noqa: E402
from app.models import (  # noqa: E402
    Category,
    Commission,
    GroupEvent,
    GroupStatus,
    Inventory,
    Leader,
    Order,
    OrderItem,
    OrderStatus,
    Pickup,
    Product,
    ProductStatus,
    Review,
    TargetType,
    User,
    UserRole,
)


fake = Faker("zh_CN")


async def clear_existing(session: AsyncSession) -> None:
    for model in [
        Commission,
        Pickup,
        OrderItem,
        Order,
        GroupEvent,
        Inventory,
        Product,
        Category,
        Leader,
        User,
        Review,
    ]:
        await session.execute(model.__table__.delete())


async def seed_categories(session: AsyncSession, count: int) -> list[Category]:
    categories: list[Category] = []
    for idx in range(count):
        category = Category(
            name=f"分类{idx + 1}",
            parent_id=None if idx < 3 else random.choice(categories[:3]).id,
            sort=idx,
        )
        session.add(category)
        categories.append(category)
    await session.flush()
    return categories


async def seed_products(
    session: AsyncSession,
    categories: list[Category],
    count: int,
) -> list[Product]:
    products: list[Product] = []
    for _ in range(count):
        category = random.choice(categories)
        price = round(random.uniform(10, 80), 2)
        group_price = round(price * random.uniform(0.6, 0.9), 2)
        product = Product(
            name=fake.word() + fake.random_letter(),
            category_id=category.id,
            price=price,
            group_price=group_price,
            status=ProductStatus.ON,
        )
        session.add(product)
        await session.flush()
        inventory = Inventory(
            product_id=product.id,
            stock=random.randint(50, 200),
            low_threshold=random.randint(5, 20),
            locked_qty=0,
        )
        session.add(inventory)
        product.inventory = inventory
        products.append(product)
    await session.flush()
    return products


async def seed_users(session: AsyncSession, total: int, leader_ratio: float = 0.2) -> tuple[list[User], list[Leader]]:
    users: list[User] = []
    leaders: list[Leader] = []
    leader_count = max(1, int(total * leader_ratio))

    for idx in range(total):
        phone = f"1{random.randint(3000000000, 3999999999)}"
        user = User(
            phone=phone,
            password_hash=get_password_hash("123456"),
            nickname=fake.name(),
            role=UserRole.USER,
        )
        session.add(user)
        await session.flush()
        users.append(user)

        if len(leaders) < leader_count:
            leader = Leader(
                user_id=user.id,
                id_card=fake.ssn(),
                bank_account=fake.iban(),
                verified=True,
            )
            user.role = UserRole.LEADER
            session.add(leader)
            leaders.append(leader)

    await session.flush()
    return users, leaders


async def seed_group_events(
    session: AsyncSession,
    leaders: list[Leader],
    products: list[Product],
    count: int,
) -> list[GroupEvent]:
    events: list[GroupEvent] = []
    now = datetime.now(timezone.utc)
    for _ in range(count):
        leader = random.choice(leaders)
        product = random.choice(products)
        start = now - timedelta(days=random.randint(0, 3))
        end = start + timedelta(days=random.randint(2, 5))
        event = GroupEvent(
            leader_id=leader.id,
            product_id=product.id,
            required_qty=random.randint(10, 30),
            current_qty=0,
            limit_per_user=random.randint(3, 6),
            start_at=start,
            end_at=end,
            status=GroupStatus.PENDING,
        )
        session.add(event)
        events.append(event)
    await session.flush()
    return events


async def seed_orders(
    session: AsyncSession,
    users: list[User],
    events: list[GroupEvent],
    max_orders: int,
) -> list[Order]:
    orders: list[Order] = []
    for event in events:
        order_count = random.randint(5, max_orders)
        for _ in range(order_count):
            buyer = random.choice(users)
            qty = random.randint(1, min(3, event.limit_per_user))
            product = await session.scalar(select(Product).where(Product.id == event.product_id))
            if not product or not product.inventory:
                continue
            total = product.group_price * qty
            order = Order(
                user_id=buyer.id,
                event_id=event.id,
                status=OrderStatus.SUCCESS,
                total_amount=total,
            )
            session.add(order)
            await session.flush()

            item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                qty=qty,
                unit_price=product.group_price,
                subtotal=total,
            )
            session.add(item)

            pickup = Pickup(
                order_id=order.id,
                qrcode=fake.uuid4()[:12],
                picked_at=None,
            )
            session.add(pickup)

            if random.random() > 0.5:
                pickup.picked_at = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 2))
                order.status = OrderStatus.PICKED

            if random.random() > 0.6:
                review = Review(
                    order_id=order.id,
                    target_type=TargetType.PRODUCT,
                    target_id=product.id,
                    rating=random.randint(3, 5),
                    content=fake.sentence(),
                )
                session.add(review)

            orders.append(order)

            event.current_qty += qty
            inv = product.inventory
            if inv.locked_qty >= qty:
                inv.locked_qty -= qty
            if inv.stock >= qty:
                inv.stock -= qty

        if event.current_qty >= event.required_qty:
            event.status = GroupStatus.SUCCESS
        else:
            event.status = GroupStatus.PENDING

    await session.flush()
    return orders


async def run_seed(users: int, products: int, events: int) -> None:
    async with async_session_factory() as session:
        await clear_existing(session)
        categories = await seed_categories(session, max(5, products // 10))
        seeded_products = await seed_products(session, categories, products)
        seeded_users, leaders = await seed_users(session, users)
        seeded_events = await seed_group_events(session, leaders, seeded_products, events)
        await seed_orders(session, seeded_users, seeded_events, max_orders=8)
        await session.commit()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed demo data for Community Group Buying system")
    parser.add_argument("--users", type=int, default=80)
    parser.add_argument("--products", type=int, default=60)
    parser.add_argument("--events", type=int, default=20)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    asyncio.run(run_seed(args.users, args.products, args.events))


if __name__ == "__main__":
    main()
