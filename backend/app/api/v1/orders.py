from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.groupbuy import OrderRead, PayOrderRequest, PickupConfirmRequest
from app.services.order_query_service import list_orders_by_user
from app.services.order_service import cancel_order, confirm_pickup, complete_order, dispatch_order, pay_order
from app.services.audit_service import log_action
from app.models.groupbuy import Pickup
from sqlalchemy.orm import selectinload


router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("", response_model=list[OrderRead])
async def my_orders(
    user_id: int | None = None,
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[OrderRead]:
    """
    获取订单列表，支持筛选
    - user_id: 按用户ID筛选（仅管理员和团长可用）
    - status: 按订单状态筛选
    - start_date: 开始时间 (YYYY-MM-DD)
    - end_date: 结束时间 (YYYY-MM-DD)
    """
    from sqlalchemy import select
    from datetime import datetime
    from app.models.groupbuy import Order as OrderModel, OrderStatus
    
    query = select(OrderModel).options(
        selectinload(OrderModel.items),
        selectinload(OrderModel.pickup).selectinload(Pickup.pickup_point),
    )
    
    # 权限检查：普通用户只能查看自己的订单
    if current_user.role == UserRole.USER:
        query = query.where(OrderModel.user_id == current_user.id)
        # 普通用户不能指定user_id参数
        user_id = None
    elif user_id is not None:
        # 管理员和团长可以按用户ID筛选
        query = query.where(OrderModel.user_id == user_id)
    elif current_user.role == UserRole.LEADER:
        # 团长默认查看自己相关的订单（可以扩展为查看自己团购活动的订单）
        pass  # 暂时不限制，可以根据需求添加
    
    # 状态筛选
    if status:
        try:
            status_enum = OrderStatus(status)
            query = query.where(OrderModel.status == status_enum)
        except ValueError:
            pass  # 忽略无效状态
    
    # 时间范围筛选
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date)
            query = query.where(OrderModel.created_at >= start_dt)
        except ValueError:
            pass
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date + "T23:59:59")
            query = query.where(OrderModel.created_at <= end_dt)
        except ValueError:
            pass
    
    result = await session.execute(query)
    orders = result.scalars().all()
    return [OrderRead.model_validate(order) for order in orders]


@router.post("/{order_id}/pay", response_model=OrderRead)
async def pay_order_endpoint(
    order_id: int,
    payload: PayOrderRequest | None = None,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> OrderRead:
    try:
        order = await pay_order(
            session,
            order_id=order_id,
            requester_id=current_user.id,
            as_admin=current_user.role == UserRole.ADMIN,
            channel=payload.channel if payload else None,
            reference=payload.reference if payload else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await log_action(
        session,
        actor_id=current_user.id,
        action="order_paid",
        entity="order",
        entity_id=order.id,
        payload={
            "status": order.status.value,
            "channel": order.pay_channel,
        },
    )
    return OrderRead.model_validate(order)


@router.post("/{order_id}/cancel", response_model=OrderRead)
async def cancel_order_endpoint(
    order_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> OrderRead:
    try:
        order = await cancel_order(
            session,
            order_id=order_id,
            requester_id=current_user.id,
            as_admin=current_user.role == UserRole.ADMIN,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await log_action(
        session,
        actor_id=current_user.id,
        action="order_cancelled",
        entity="order",
        entity_id=order.id,
        payload={"status": order.status.value},
    )
    return OrderRead.model_validate(order)


@router.post("/{order_id}/confirm-pickup", response_model=OrderRead)
async def confirm_pickup_endpoint(
    order_id: int,
    payload: PickupConfirmRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> OrderRead:
    try:
        order = await confirm_pickup(
            session,
            order_id=order_id,
            qrcode=payload.qrcode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await log_action(
        session,
        actor_id=current_user.id,
        action="order_picked",
        entity="order",
        entity_id=order.id,
        payload={"status": order.status.value},
    )
    return OrderRead.model_validate(order)


@router.post("/{order_id}/dispatch", response_model=OrderRead)
async def dispatch_order_endpoint(
    order_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> OrderRead:
    """团长发货：将已成团订单标记为待取件"""
    if current_user.role != UserRole.LEADER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only leaders can dispatch orders"
        )
    
    # 获取团长ID
    from sqlalchemy import select
    from app.models.leader import Leader
    result = await session.execute(select(Leader).where(Leader.user_id == current_user.id))
    leader = result.scalar_one_or_none()
    
    if not leader:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Leader profile not found"
        )
    
    try:
        order = await dispatch_order(session, order_id=order_id, leader_id=leader.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await log_action(
        session,
        actor_id=current_user.id,
        action="order_dispatched",
        entity="order",
        entity_id=order.id,
        payload={"status": order.status.value},
    )
    return OrderRead.model_validate(order)


@router.post("/{order_id}/complete", response_model=OrderRead)
async def complete_order_endpoint(
    order_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> OrderRead:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can complete orders"
        )
    
    try:
        order = await complete_order(session, order_id=order_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await log_action(
        session,
        actor_id=current_user.id,
        action="order_completed",
        entity="order",
        entity_id=order.id,
        payload={"status": order.status.value},
    )
    return OrderRead.model_validate(order)
