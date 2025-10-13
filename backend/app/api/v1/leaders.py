from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.leader import LeaderApplicationRequest, LeaderRead
from app.schemas.user import UserRead
from app.services.leader_service import apply_for_leader, get_leader_by_user_id, verify_leader
from app.services.audit_service import log_action


router = APIRouter(prefix="/leaders", tags=["Leaders"])


def _ensure_admin(user: User) -> None:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


@router.post("/apply", response_model=LeaderRead, status_code=status.HTTP_201_CREATED)
async def apply_leader(
    payload: LeaderApplicationRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> LeaderRead:
    existing = await get_leader_by_user_id(session, current_user.id)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Application already submitted")
    try:
        leader = await apply_for_leader(
            session,
            user_id=current_user.id,
            id_card=payload.id_card,
            bank_account=payload.bank_account,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    await log_action(
        session,
        actor_id=current_user.id,
        action="leader_applied",
        entity="leader",
        entity_id=leader.id,
        payload={"id_card": payload.id_card},
    )
    return LeaderRead.model_validate(leader)


@router.put("/{leader_id}/verify", response_model=UserRead)
async def leader_verify(
    leader_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> UserRead:
    _ensure_admin(current_user)
    try:
        leader = await verify_leader(session, leader_id, True)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await log_action(
        session,
        actor_id=current_user.id,
        action="leader_verified",
        entity="leader",
        entity_id=leader.id,
        payload={"verified": leader.verified},
    )
    return UserRead.model_validate(leader.user)
