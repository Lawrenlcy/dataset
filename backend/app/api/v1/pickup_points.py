from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.groupbuy import PickupPoint
from app.models.catalog import Product
from app.models.leader import Leader
from app.schemas.logistics import PickupPointCreate, PickupPointRead, PickupPointUpdate
from app.services.audit_service import log_action


router = APIRouter(prefix="/pickup-points", tags=["Pickup Points"])


def _ensure_leader(user: User) -> None:
    if user.role not in (UserRole.ADMIN, UserRole.LEADER):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Leader or Admin only")


@router.get("", response_model=list[PickupPointRead])
async def list_pickup_points(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    product_id: int | None = Query(None, description="根据商品ID筛选自提点"),
    leader_id: int | None = Query(None, description="根据团长ID筛选自提点"),
) -> list[PickupPointRead]:
    """获取自提点列表，支持按商品或团长筛选"""
    _ensure_leader(current_user)
    
    # 如果提供了product_id，通过商品找到团长
    if product_id:
        product_result = await session.execute(
            select(Product).where(Product.id == product_id)
        )
        product = product_result.scalar_one_or_none()
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        leader_id = product.leader_id
        if not leader_id:
            return []  # 商品没有关联团长，返回空列表
    
    # 构建查询，预加载leader和user关系
    query = select(PickupPoint).options(
        selectinload(PickupPoint.leader).selectinload(Leader.user)
    )
    
    if leader_id:
        query = query.where(PickupPoint.leader_id == leader_id)
    elif current_user.role == UserRole.ADMIN:
        # 管理员可以查看所有自提点
        pass
    else:
        # 团长只能查看自己的自提点
        leader_result = await session.execute(
            select(Leader).where(Leader.user_id == current_user.id)
        )
        leader = leader_result.scalar_one_or_none()
        if not leader:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Leader profile not found")
        query = query.where(PickupPoint.leader_id == leader.id)
    
    result = await session.execute(query)
    points = result.scalars().all()
    return [PickupPointRead.from_model(point) for point in points]


@router.post("", response_model=PickupPointRead, status_code=status.HTTP_201_CREATED)
async def create_pickup_point(
    payload: PickupPointCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> PickupPointRead:
    """创建新的自提点"""
    _ensure_leader(current_user)
    
    if current_user.role == UserRole.LEADER:
        # 查询团长信息
        leader_result = await session.execute(
            select(Leader).where(Leader.user_id == current_user.id)
        )
        leader = leader_result.scalar_one_or_none()
        if not leader:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Leader profile not found")
        leader_id = leader.id
    else:
        # 管理员创建时可以不指定团长
        leader_id = None
    
    pickup_point = PickupPoint(
        name=payload.name,
        address=payload.address,
        leader_id=leader_id,
    )
    session.add(pickup_point)
    await session.commit()
    # 重新加载自提点，包含关联数据
    result = await session.execute(
        select(PickupPoint)
        .where(PickupPoint.id == pickup_point.id)
        .options(selectinload(PickupPoint.leader).selectinload(Leader.user))
    )
    pickup_point = result.scalar_one()
    
    await log_action(
        session,
        actor_id=current_user.id,
        action="pickup_point_created",
        entity="pickup_point",
        entity_id=pickup_point.id,
        payload={"name": pickup_point.name},
    )
    
    return PickupPointRead.from_model(pickup_point)


@router.get("/{point_id}", response_model=PickupPointRead)
async def get_pickup_point(
    point_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> PickupPointRead:
    """获取单个自提点详情"""
    _ensure_leader(current_user)
    
    result = await session.execute(
        select(PickupPoint)
        .where(PickupPoint.id == point_id)
        .options(selectinload(PickupPoint.leader).selectinload(Leader.user))
    )
    pickup_point = result.scalar_one_or_none()
    if not pickup_point:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup point not found")
    
    # 验证权限：团长只能查看自己的自提点
    if current_user.role == UserRole.LEADER:
        leader_result = await session.execute(
            select(Leader).where(Leader.user_id == current_user.id)
        )
        leader = leader_result.scalar_one_or_none()
        if not leader or pickup_point.leader_id != leader.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    return PickupPointRead.from_model(pickup_point)


@router.put("/{point_id}", response_model=PickupPointRead)
async def update_pickup_point(
    point_id: int,
    payload: PickupPointUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> PickupPointRead:
    """更新自提点信息"""
    _ensure_leader(current_user)
    
    pickup_point = await session.get(PickupPoint, point_id)
    if not pickup_point:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup point not found")
    
    # 验证权限：团长只能编辑自己的自提点
    if current_user.role == UserRole.LEADER:
        leader_result = await session.execute(
            select(Leader).where(Leader.user_id == current_user.id)
        )
        leader = leader_result.scalar_one_or_none()
        if not leader or pickup_point.leader_id != leader.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    if payload.name is not None:
        pickup_point.name = payload.name
    if payload.address is not None:
        pickup_point.address = payload.address
    
    await session.commit()
    await session.refresh(pickup_point)
    
    await log_action(
        session,
        actor_id=current_user.id,
        action="pickup_point_updated",
        entity="pickup_point",
        entity_id=pickup_point.id,
        payload=payload.model_dump(exclude_unset=True),
    )
    
    return PickupPointRead.from_model(pickup_point)


@router.delete("/{point_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pickup_point(
    point_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> None:
    """删除自提点"""
    _ensure_leader(current_user)
    
    pickup_point = await session.get(PickupPoint, point_id)
    if not pickup_point:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup point not found")
    
    # 验证权限：团长只能删除自己的自提点
    if current_user.role == UserRole.LEADER:
        leader_result = await session.execute(
            select(Leader).where(Leader.user_id == current_user.id)
        )
        leader = leader_result.scalar_one_or_none()
        if not leader or pickup_point.leader_id != leader.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    await log_action(
        session,
        actor_id=current_user.id,
        action="pickup_point_deleted",
        entity="pickup_point",
        entity_id=pickup_point.id,
        payload={"name": pickup_point.name},
    )
    
    await session.delete(pickup_point)
    await session.commit()
