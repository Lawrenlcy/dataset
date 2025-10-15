from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.catalog import ProductRead
from app.schemas.groupbuy import (
    GroupEventDetail,
    GroupEventListItem,
    GroupEventCreate,
    JoinGroupRequest,
    JoinGroupResponse,
    LeaderBrief,
    OrderRead,
)
from app.schemas.logistics import PickupPointRead
from app.services.groupbuy_service import create_group_event, get_group_event_by_id, list_active_group_events
from app.services.audit_service import log_action
from app.services.leader_service import get_leader_by_id, get_leader_by_user_id
from app.services.order_service import OrderCreationError, create_group_order, dispatch_group_event
from app.services.order_query_service import list_orders_by_event
from app.services.pickup_service import list_pickup_points_by_leader


router = APIRouter(prefix="/group-events", tags=["Group Events"])


def _to_list_item(event) -> GroupEventListItem:
    product_schema = ProductRead.model_validate(event.product)
    leader = event.leader
    leader_schema = LeaderBrief(
        id=leader.id if leader else 0,
        nickname=leader.user.nickname if leader and leader.user else None,
    )
    return GroupEventListItem(
        id=event.id,
        required_qty=event.required_qty,
        current_qty=event.current_qty,
        limit_per_user=event.limit_per_user,
        status=event.status,
        start_at=event.start_at,
        end_at=event.end_at,
        product=product_schema,
        leader=leader_schema,
    )


@router.get("", response_model=list[GroupEventListItem])
async def list_group_events(
    leader_id: int | None = None,
    session: AsyncSession = Depends(get_db)
) -> list[GroupEventListItem]:
    events = await list_active_group_events(session, leader_id=leader_id)
    return [_to_list_item(event) for event in events]


@router.get("/{event_id}", response_model=GroupEventDetail)
async def get_group_event(event_id: int, session: AsyncSession = Depends(get_db)) -> GroupEventDetail:
    event = await get_group_event_by_id(session, event_id)
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group event not found")
    item = _to_list_item(event)
    remaining_qty = max(event.required_qty - event.current_qty, 0)
    return GroupEventDetail(**item.model_dump(), remaining_qty=remaining_qty)


def _ensure_leader(user: User) -> None:
    if user.role not in (UserRole.LEADER, UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Leader only")


@router.post("", response_model=GroupEventDetail, status_code=status.HTTP_201_CREATED)
async def create_group_event_endpoint(
    payload: GroupEventCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> GroupEventDetail:
    _ensure_leader(current_user)
    try:
        if current_user.role == UserRole.LEADER:
            # ✅ 显式查询，避免lazy loading导致的MissingGreenlet错误
            leader_record = await get_leader_by_user_id(session, current_user.id)
            if leader_record is None:
                raise ValueError("Leader profile missing")
            leader_id = leader_record.id
        else:
            leader_id = payload.leader_id
            if leader_id is None:
                raise ValueError("leader_id required for admin")
            leader_record = await get_leader_by_id(session, leader_id)
            if leader_record is None:
                raise ValueError("Leader not found")

        event = await create_group_event(
            session,
            leader_id=leader_id,
            product_id=payload.product_id,
            required_qty=payload.required_qty,
            limit_per_user=payload.limit_per_user,
            start_at=payload.start_at,
            end_at=payload.end_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    detail = _to_list_item(event)
    remaining_qty = max(event.required_qty - event.current_qty, 0)

    await log_action(
        session,
        actor_id=current_user.id,
        action="group_event_created",
        entity="group_event",
        entity_id=event.id,
        payload={"product_id": event.product_id, "required_qty": event.required_qty},
    )

    return GroupEventDetail(**detail.model_dump(), remaining_qty=remaining_qty)


@router.post("/{event_id}/join", response_model=JoinGroupResponse)
async def join_group_event(
    event_id: int,
    payload: JoinGroupRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> JoinGroupResponse:
    try:
        order = await create_group_order(
            session,
            user_id=current_user.id,
            event_id=event_id,
            qty=payload.qty,
            pickup_point_id=payload.pickup_point_id,
        )
    except OrderCreationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await log_action(
        session,
        actor_id=current_user.id,
        action="join_group_event",
        entity="group_event",
        entity_id=event_id,
        payload={"qty": payload.qty},
    )

    return JoinGroupResponse(order=OrderRead.model_validate(order))


@router.get("/{event_id}/orders", response_model=list[OrderRead])
async def get_event_orders(
    event_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[OrderRead]:
    """Get all orders for a specific event (for leaders/admins)"""
    event = await get_group_event_by_id(session, event_id)
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    
    # Check if user is the leader of this event or an admin
    if current_user.role != UserRole.ADMIN:
        # 获取当前用户的leader记录
        leader = await get_leader_by_user_id(session, current_user.id)
        if not leader or leader.id != event.leader_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    
    orders = await list_orders_by_event(session, event_id)
    return [OrderRead.model_validate(order) for order in orders]


@router.get("/{event_id}/pickup-points", response_model=list[PickupPointRead])
async def get_event_pickup_points(
    event_id: int,
    session: AsyncSession = Depends(get_db),
) -> list[PickupPointRead]:
    event = await get_group_event_by_id(session, event_id)
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    points = await list_pickup_points_by_leader(session, event.leader_id)
    return [PickupPointRead.model_validate(point) for point in points]


@router.post("/{event_id}/dispatch", response_model=dict)
async def dispatch_event_orders(
    event_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    """团长对整个拼团活动发货：批量将该活动下所有已成团订单标记为待取件"""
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
        updated_orders = await dispatch_group_event(session, event_id=event_id, leader_id=leader.id)
        
        await log_action(
            session,
            actor_id=current_user.id,
            action="group_event_dispatched",
            entity="group_event",
            entity_id=event_id,
            payload={
                "order_count": len(updated_orders),
                "order_ids": [order.id for order in updated_orders]
            },
        )
        
        return {
            "message": "发货成功",
            "event_id": event_id,
            "dispatched_orders": len(updated_orders),
            "order_ids": [order.id for order in updated_orders]
        }
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
