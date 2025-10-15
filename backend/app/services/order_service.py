from datetime import datetime, timezone
from decimal import Decimal
import secrets

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.catalog import Inventory, Product
from app.models.groupbuy import GroupEvent, GroupStatus, Order, OrderItem, OrderStatus, Pickup, PickupPoint


class OrderCreationError(Exception):
    pass


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


async def _lock_group_event(session: AsyncSession, event_id: int) -> GroupEvent | None:
    query = (
        select(GroupEvent)
        .options(joinedload(GroupEvent.product))
        .where(GroupEvent.id == event_id)
        .with_for_update()
    )
    result = await session.execute(query)
    return result.scalar_one_or_none()


async def _lock_inventory(session: AsyncSession, product_id: int) -> Inventory | None:
    result = await session.execute(
        select(Inventory).where(Inventory.product_id == product_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def _get_user_committed_qty(session: AsyncSession, user_id: int, event_id: int) -> int:
    qty_query = (
        select(func.coalesce(func.sum(OrderItem.qty), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.user_id == user_id,
            Order.event_id == event_id,
            Order.status.in_([
                OrderStatus.PENDING_PAYMENT,
                OrderStatus.PENDING_GROUP,
                OrderStatus.GROUP_SUCCESS,
                OrderStatus.PENDING_PICKUP,
                OrderStatus.PICKED,
                OrderStatus.COMPLETED
            ]),
        )
    )
    result = await session.execute(qty_query)
    return int(result.scalar_one())


async def create_group_order(
    session: AsyncSession,
    *,
    user_id: int,
    event_id: int,
    qty: int,
    pickup_point_id: int | None = None,
) -> Order:
    if qty <= 0:
        raise OrderCreationError("Quantity must be greater than zero")

    event = await _lock_group_event(session, event_id)
    if not event:
        raise OrderCreationError("Group event not found")

    now = datetime.now(timezone.utc)
    start_at = _ensure_utc(event.start_at)
    end_at = _ensure_utc(event.end_at)
    if event.status != GroupStatus.PENDING:
        raise OrderCreationError("Group event is not open")
    if start_at > now or end_at < now:
        raise OrderCreationError("Group event is not active")

    inventory = await _lock_inventory(session, event.product_id)
    if not inventory:
        raise OrderCreationError("Inventory not set for product")

    committed_qty = await _get_user_committed_qty(session, user_id, event_id)
    if committed_qty + qty > event.limit_per_user:
        raise OrderCreationError("Exceeds per-user limit")

    available = inventory.stock - inventory.locked_qty
    if available < qty:
        raise OrderCreationError("Insufficient stock")

    product: Product = event.product
    total_amount = Decimal(product.group_price) * Decimal(qty)

    order = Order(
        user_id=user_id,
        event_id=event.id,
        status=OrderStatus.PENDING_PAYMENT,
        total_amount=total_amount,
    )
    session.add(order)
    await session.flush()

    order_item = OrderItem(
        order_id=order.id,
        product_id=product.id,
        qty=qty,
        unit_price=product.group_price,
        subtotal=product.group_price * qty,
    )
    session.add(order_item)

    pickup_point: PickupPoint | None = None
    if pickup_point_id is not None:
        pickup_point = await session.get(PickupPoint, pickup_point_id)
        if not pickup_point:
            raise OrderCreationError("Pickup point not found")
        if pickup_point.leader_id not in (None, event.leader_id):
            raise OrderCreationError("Pickup point does not belong to leader")

    pickup = Pickup(
        order_id=order.id,
        qrcode=secrets.token_urlsafe(8),
        pickup_point_id=pickup_point_id,
    )
    session.add(pickup)

    event.current_qty += qty
    inventory.locked_qty += qty

    group_just_succeeded = False
    if event.current_qty >= event.required_qty and event.status != GroupStatus.SUCCESS:
        event.status = GroupStatus.SUCCESS
        group_just_succeeded = True

    await session.flush()
    
    # 如果刚达成成团，更新所有待成团订单状态
    if group_just_succeeded:
        await update_orders_on_group_success(session, event.id)
    
    await session.refresh(order, attribute_names=["items", "pickup"])
    if order.pickup:
        await session.refresh(order.pickup, attribute_names=["pickup_point"])
    return order


async def _lock_order(session: AsyncSession, order_id: int) -> Order | None:
    from app.models.leader import Leader
    query = (
        select(Order)
        .options(
            selectinload(Order.items),
            selectinload(Order.pickup).selectinload(Pickup.pickup_point),
            selectinload(Order.event).selectinload(GroupEvent.product).selectinload(Product.inventory),
            selectinload(Order.event).selectinload(GroupEvent.leader),
        )
        .where(Order.id == order_id)
        .with_for_update()
    )
    result = await session.execute(query)
    return result.scalar_one_or_none()


def _order_total_quantity(order: Order) -> int:
    return sum(item.qty for item in order.items)


async def pay_order(
    session: AsyncSession,
    *,
    order_id: int,
    requester_id: int,
    as_admin: bool = False,
    channel: str | None = None,
    reference: str | None = None,
) -> Order:
    order = await _lock_order(session, order_id)
    if not order:
        raise ValueError("Order not found")
    if not as_admin and order.user_id != requester_id:
        raise ValueError("Forbidden")
    
    # 演示模式：放宽支付状态限制，允许已支付订单再次"支付"
    # 如果订单已经是成功状态，直接返回
    if order.status in [OrderStatus.GROUP_SUCCESS, OrderStatus.PENDING_PICKUP, OrderStatus.PICKED, OrderStatus.COMPLETED]:
        # 已支付订单，直接返回（演示用）
        return order
    
    # 只拒绝已取消的订单
    if order.status == OrderStatus.CANCELLED:
        raise ValueError("Cannot pay cancelled order")

    qty = _order_total_quantity(order)
    event = order.event
    inventory = event.product.inventory if event and event.product else None

    # 只有在未支付状态才处理库存
    if order.status in [OrderStatus.PENDING_PAYMENT, OrderStatus.PENDING_GROUP]:
        if inventory:
            # 放宽库存检查，只确保有足够的总库存
            if inventory.locked_qty >= qty:
                inventory.locked_qty -= qty
            if inventory.stock >= qty:
                inventory.stock -= qty
            # 演示模式：即使库存不足也继续（不抛出错误）

    # 根据成团状态决定订单状态
    if event and event.status == GroupStatus.SUCCESS:
        order.status = OrderStatus.GROUP_SUCCESS
    else:
        order.status = OrderStatus.PENDING_GROUP
    
    order.pay_channel = channel or "demo"
    order.pay_reference = reference or f"DEMO-{order.id}"
    await session.flush()
    await session.refresh(order, attribute_names=["items", "pickup"])
    return order


async def cancel_order(
    session: AsyncSession,
    *,
    order_id: int,
    requester_id: int,
    as_admin: bool = False,
) -> Order:
    order = await _lock_order(session, order_id)
    if not order:
        raise ValueError("Order not found")
    if order.status == OrderStatus.CANCELLED:
        return order
    if order.status not in [OrderStatus.PENDING_PAYMENT, OrderStatus.PENDING_GROUP]:
        raise ValueError("Cannot cancel at current status")
    if not as_admin and order.user_id != requester_id:
        raise ValueError("Forbidden")

    qty = _order_total_quantity(order)
    event = order.event
    inventory = event.product.inventory if event and event.product else None

    if event:
        event.current_qty = max(event.current_qty - qty, 0)
        if event.current_qty < event.required_qty and event.status == GroupStatus.SUCCESS:
            event.status = GroupStatus.PENDING

    if inventory:
        inventory.locked_qty = max(inventory.locked_qty - qty, 0)

    order.status = OrderStatus.CANCELLED
    await session.flush()
    await session.refresh(order, attribute_names=["items", "pickup"])
    return order


async def update_orders_on_group_success(session: AsyncSession, event_id: int) -> list[Order]:
    """当成团成功时，将所有待成团订单更新为已成团状态"""
    query = (
        select(Order)
        .where(
            Order.event_id == event_id,
            Order.status == OrderStatus.PENDING_GROUP
        )
        .with_for_update()
    )
    result = await session.execute(query)
    orders = result.scalars().all()
    
    for order in orders:
        order.status = OrderStatus.GROUP_SUCCESS
    
    await session.flush()
    return list(orders)


async def confirm_pickup(
    session: AsyncSession,
    *,
    order_id: int,
    qrcode: str,
) -> Order:
    """确认取件，需要提供正确的提货码，并自动计算团长提成"""
    order = await _lock_order(session, order_id)
    if not order:
        raise ValueError("Order not found")
    
    if order.status != OrderStatus.PENDING_PICKUP:
        raise ValueError("Order must be in PENDING_PICKUP status")
    
    if not order.pickup or order.pickup.qrcode != qrcode:
        raise ValueError("Invalid pickup code")
    
    order.status = OrderStatus.PICKED
    order.pickup.picked_at = datetime.now(timezone.utc)
    
    # 自动计算团长提成
    if order.event and order.event.leader:
        from app.models.groupbuy import Commission
        from decimal import Decimal
        
        # 检查是否已经创建过提成记录
        existing_commission_query = select(Commission).where(Commission.order_id == order.id)
        existing_result = await session.execute(existing_commission_query)
        existing_commission = existing_result.scalar_one_or_none()
        
        if not existing_commission:
            leader = order.event.leader
            commission_amount = order.total_amount * leader.commission_rate
            
            commission = Commission(
                leader_id=leader.id,
                order_id=order.id,
                amount=commission_amount,
                settled=False,
            )
            session.add(commission)
    
    await session.flush()
    await session.refresh(order, attribute_names=["items", "pickup"])
    return order


async def dispatch_order(session: AsyncSession, order_id: int, leader_id: int) -> Order:
    """团长发货：将已成团订单标记为待取件（已弃用，使用 dispatch_group_event）"""
    order = await _lock_order(session, order_id)
    if not order:
        raise ValueError("Order not found")
    
    # 检查订单是否属于该团长的活动
    if order.event.leader_id != leader_id:
        raise ValueError("You can only dispatch orders from your own group events")
    
    if order.status != OrderStatus.GROUP_SUCCESS:
        raise ValueError("Only completed group orders can be dispatched")
    
    order.status = OrderStatus.PENDING_PICKUP
    await session.flush()
    await session.refresh(order, attribute_names=["items", "pickup"])
    return order


async def dispatch_group_event(session: AsyncSession, event_id: int, leader_id: int) -> list[Order]:
    """团长对整个拼团活动发货：将该活动下所有已成团订单批量标记为待取件"""
    # 获取拼团活动
    event = await _lock_group_event(session, event_id)
    if not event:
        raise ValueError("Group event not found")
    
    # 检查是否是该团长的活动
    if event.leader_id != leader_id:
        raise ValueError("You can only dispatch your own group events")
    
    # 检查活动是否已成团
    if event.status != GroupStatus.SUCCESS:
        raise ValueError("Only successful group events can be dispatched")
    
    # 查询该活动下所有已成团的订单
    query = (
        select(Order)
        .where(
            Order.event_id == event_id,
            Order.status == OrderStatus.GROUP_SUCCESS
        )
        .with_for_update()
    )
    result = await session.execute(query)
    orders = result.scalars().all()
    
    if not orders:
        raise ValueError("No orders to dispatch")
    
    # 批量更新订单状态为待取件
    updated_orders = []
    for order in orders:
        order.status = OrderStatus.PENDING_PICKUP
        updated_orders.append(order)
    
    await session.flush()
    
    # 刷新订单数据
    for order in updated_orders:
        await session.refresh(order, attribute_names=["items", "pickup", "user"])
    
    return updated_orders


async def complete_order(session: AsyncSession, order_id: int) -> Order:
    """将已取件订单标记为交易成功"""
    order = await _lock_order(session, order_id)
    if not order:
        raise ValueError("Order not found")
    
    if order.status != OrderStatus.PICKED:
        raise ValueError("Order must be picked up first")
    
    order.status = OrderStatus.COMPLETED
    await session.flush()
    await session.refresh(order, attribute_names=["items", "pickup"])
    return order


__all__ = [
    "create_group_order",
    "OrderCreationError",
    "pay_order",
    "cancel_order",
    "update_orders_on_group_success",
    "confirm_pickup",
    "dispatch_order",
    "dispatch_group_event",
    "complete_order",
]
