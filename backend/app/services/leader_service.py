from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.leader import Leader, LeaderStatus
from app.models.user import User, UserRole


async def get_leader_by_id(session: AsyncSession, leader_id: int) -> Leader | None:
    result = await session.execute(select(Leader).where(Leader.id == leader_id))
    return result.scalar_one_or_none()


async def get_leader_by_user_id(session: AsyncSession, user_id: int) -> Leader | None:
    result = await session.execute(select(Leader).where(Leader.user_id == user_id))
    return result.scalar_one_or_none()


async def apply_for_leader(
    session: AsyncSession,
    *,
    user_id: int,
    name: str,
    id_card: str,
    bank_account: str | None = None,
) -> Leader:
    existing = await get_leader_by_user_id(session, user_id)
    if existing:
        if existing.status == LeaderStatus.REJECTED:
            existing.name = name
            existing.id_card = id_card
            existing.bank_account = bank_account
            existing.status = LeaderStatus.PENDING
            existing.verified = False
            await session.flush()
            await session.refresh(existing)
            return existing
        raise ValueError("Leader application already exists")

    leader = Leader(
        user_id=user_id,
        name=name,
        id_card=id_card,
        bank_account=bank_account,
        verified=False,
        status=LeaderStatus.PENDING,
    )
    session.add(leader)

    await session.flush()
    await session.refresh(leader)
    return leader


async def verify_leader(session: AsyncSession, leader_id: int, approved: bool) -> Leader:
    leader = await get_leader_by_id(session, leader_id)
    if not leader:
        raise ValueError("Leader not found")
    user = leader.user or await session.get(User, leader.user_id)
    if approved:
        leader.status = LeaderStatus.APPROVED
        leader.verified = True
        if user:
            user.role = UserRole.LEADER
    else:
        leader.status = LeaderStatus.REJECTED
        leader.verified = False
        if user and user.role == UserRole.LEADER:
            user.role = UserRole.USER
    await session.flush()
    await session.refresh(leader)
    return leader


async def list_leader_applications(
    session: AsyncSession, *, status: LeaderStatus | None = None
) -> list[Leader]:
    query = (
        select(Leader)
        .options(selectinload(Leader.user))
        .order_by(Leader.created_at.desc())
    )
    if status is not None:
        query = query.where(Leader.status == status)
    result = await session.execute(query)
    return list(result.scalars().all())


__all__ = [
    "verify_leader",
    "get_leader_by_id",
    "get_leader_by_user_id",
    "apply_for_leader",
    "list_leader_applications",
]
