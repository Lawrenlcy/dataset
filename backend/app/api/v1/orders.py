from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.groupbuy import OrderRead, PayOrderRequest, PickupConfirmRequest
from app.services.order_query_service import list_orders_by_user
from app.services.order_service import cancel_order, confirm_pickup, complete_order, pay_order
from app.services.audit_service import log_action


router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("", response_model=list[OrderRead])
async def my_orders(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[OrderRead]:
    orders = await list_orders_by_user(session, current_user.id)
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
