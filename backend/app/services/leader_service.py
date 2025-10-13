from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.leader import Leader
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
    id_card: str,
    bank_account: str | None = None,
) -> Leader:
    existing = await get_leader_by_user_id(session, user_id)
    if existing:
        raise ValueError("Leader application already exists")

    leader = Leader(user_id=user_id, id_card=id_card, bank_account=bank_account, verified=False)
    session.add(leader)

    user = await session.get(User, user_id)
    if user:
        user.role = UserRole.LEADER

    await session.flush()
    await session.refresh(leader)
    return leader


async def verify_leader(session: AsyncSession, leader_id: int, verified: bool) -> Leader:
    leader = await get_leader_by_id(session, leader_id)
    if not leader:
        raise ValueError("Leader not found")
    leader.verified = verified
    await session.flush()
    await session.refresh(leader)
    return leader


__all__ = [
    "verify_leader",
    "get_leader_by_id",
    "get_leader_by_user_id",
    "apply_for_leader",
]
