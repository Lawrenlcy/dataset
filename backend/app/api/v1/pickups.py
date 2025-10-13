from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.logistics import PickupRead
from app.services.pickup_service import PickupError, verify_pickup
from app.services.audit_service import log_action


router = APIRouter(prefix="/pickups", tags=["Pickups"])


def _ensure_leader(user: User) -> None:
    if user.role not in (UserRole.LEADER, UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Leader only")


@router.post("/{order_id}/verify", response_model=PickupRead)
async def verify_order_pickup(
    order_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> PickupRead:
    _ensure_leader(current_user)
    try:
        pickup = await verify_pickup(session, order_id, current_user.id)
    except PickupError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    await log_action(
        session,
        actor_id=current_user.id,
        action="pickup_verified",
        entity="order",
        entity_id=order_id,
        payload={"picked_at": pickup.picked_at.isoformat() if pickup.picked_at else None},
    )
    return PickupRead.model_validate(pickup)
