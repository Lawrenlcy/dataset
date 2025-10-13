from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.security import get_password_hash, verify_password
from app.models.user import User


async def get_user_by_phone(session: AsyncSession, phone: str) -> User | None:
    result = await session.execute(select(User).where(User.phone == phone))
    return result.scalar_one_or_none()


async def create_user(session: AsyncSession, *, phone: str, password: str, nickname: str | None = None) -> User:
    user = User(phone=phone, password_hash=get_password_hash(password), nickname=nickname)
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


async def authenticate_user(session: AsyncSession, phone: str, password: str) -> User | None:
    user = await get_user_by_phone(session, phone)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


__all__ = ["get_user_by_phone", "create_user", "authenticate_user"]
