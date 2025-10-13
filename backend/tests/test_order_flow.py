from datetime import datetime, timedelta, timezone

import pytest

from app.core.security import get_password_hash
from app.models import (
    Category,
    GroupEvent,
    GroupStatus,
    Inventory,
    Leader,
    Product,
    ProductStatus,
    User,
    UserRole,
)


async def _create_sample_data(session):
    category = Category(name="生鲜", sort=0, is_active=True)
    session.add(category)
    await session.flush()

    product = Product(
        name="有机蔬菜套餐",
        category_id=category.id,
        price=20,
        group_price=15,
        status=ProductStatus.ON,
    )
    session.add(product)
    await session.flush()

    inventory = Inventory(product_id=product.id, stock=100, low_threshold=10, locked_qty=0)
    session.add(inventory)

    leader_user = User(
        phone="18800001111",
        password_hash=get_password_hash("leader123"),
        nickname="团长A",
        role=UserRole.LEADER,
    )
    session.add(leader_user)
    await session.flush()

    leader = Leader(user_id=leader_user.id, id_card="440301199001011234", bank_account="6222021234567890", verified=True)
    session.add(leader)
    await session.flush()

    now = datetime.now(timezone.utc)
    event = GroupEvent(
        leader_id=leader.id,
        product_id=product.id,
        required_qty=10,
        current_qty=0,
        limit_per_user=3,
        start_at=now - timedelta(days=1),
        end_at=now + timedelta(days=2),
        status=GroupStatus.PENDING,
    )
    session.add(event)
    await session.commit()
    return event


@pytest.mark.asyncio
async def test_user_can_join_and_pay_order(client, session_maker):
    async with session_maker() as session:
        event = await _create_sample_data(session)

    register_payload = {"phone": "17700002222", "password": "user123", "nickname": "测试用户"}
    register_response = await client.post("/api/v1/users", json=register_payload)
    assert register_response.status_code == 200
    user_id = register_response.json()["id"]

    login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": register_payload["phone"], "password": register_payload["password"]},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    join_response = await client.post(
        f"/api/v1/group-events/{event.id}/join",
        json={"qty": 2},
        headers=headers,
    )
    assert join_response.status_code == 200
    order_data = join_response.json()["order"]
    assert order_data["event_id"] == event.id
    assert order_data["user_id"] == user_id

    pay_response = await client.post(
        f"/api/v1/orders/{order_data['id']}/pay",
        json={"channel": "wechat", "reference": "TEST123"},
        headers=headers,
    )
    assert pay_response.status_code == 200
    paid_order = pay_response.json()
    assert paid_order["status"] in ("已成团", "已取件")
    assert paid_order["pay_channel"] == "wechat"

    orders_response = await client.get("/api/v1/orders", headers=headers)
    assert orders_response.status_code == 200
    orders = orders_response.json()
    assert len(orders) == 1
    assert orders[0]["status"] == paid_order["status"]
