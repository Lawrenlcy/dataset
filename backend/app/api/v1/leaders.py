from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.leader import LeaderStatus
from app.schemas.leader import LeaderApplicationRequest, LeaderCommissionUpdate, LeaderRead, LeaderReviewRequest
from app.services.leader_service import (
    apply_for_leader,
    get_leader_by_user_id,
    list_leader_applications,
    verify_leader,
)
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
    if existing and existing.status != LeaderStatus.REJECTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Application already submitted")
    try:
        leader = await apply_for_leader(
            session,
            user_id=current_user.id,
            name=payload.name,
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


@router.get("/me", response_model=LeaderRead)
async def get_my_leader_profile(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> LeaderRead:
    leader = await get_leader_by_user_id(session, current_user.id)
    if not leader:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leader profile not found")
    return LeaderRead.model_validate(leader)


@router.get("/applications", response_model=list[LeaderRead])
async def list_applications(
    status: LeaderStatus | None = None,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[LeaderRead]:
    _ensure_admin(current_user)
    leaders = await list_leader_applications(session, status=status)
    return [LeaderRead.model_validate(leader) for leader in leaders]


@router.put("/{leader_id}/review", response_model=LeaderRead)
async def leader_review(
    leader_id: int,
    payload: LeaderReviewRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> LeaderRead:
    _ensure_admin(current_user)
    try:
        leader = await verify_leader(session, leader_id, payload.approved)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await log_action(
        session,
        actor_id=current_user.id,
        action="leader_reviewed",
        entity="leader",
        entity_id=leader.id,
        payload={"status": leader.status.value},
    )
    return LeaderRead.model_validate(leader)


@router.put("/{leader_id}/commission", response_model=LeaderRead)
async def update_leader_commission(
    leader_id: int,
    payload: LeaderCommissionUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> LeaderRead:
    _ensure_admin(current_user)
    
    from app.models.leader import Leader
    leader = await session.get(Leader, leader_id)
    if not leader:
        raise HTTPException(status_code=404, detail="Leader not found")
    
    leader.commission_rate = payload.commission_rate
    await session.commit()
    await session.refresh(leader)
    
    await log_action(
        session,
        actor_id=current_user.id,
        action="commission_updated",
        entity="leader",
        entity_id=leader.id,
        payload={"commission_rate": str(payload.commission_rate)},
    )
    
    return LeaderRead.model_validate(leader)
