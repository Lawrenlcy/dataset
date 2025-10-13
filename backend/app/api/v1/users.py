from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import PasswordChange, UserCreate, UserRead
from app.services.user_service import change_user_password, create_user, get_user_by_phone


router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserRead, status_code=status.HTTP_200_OK)
async def register_user(payload: UserCreate, session: AsyncSession = Depends(get_db)) -> UserRead:
    existing = await get_user_by_phone(session, payload.phone)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Phone already registered")
    user = await create_user(session, phone=payload.phone, password=payload.password, nickname=payload.nickname)
    return UserRead.model_validate(user)


@router.post("/change-password", status_code=status.HTTP_200_OK)
async def update_password(
    payload: PasswordChange,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    success = await change_user_password(
        session,
        user_id=current_user.id,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    return {"message": "Password updated successfully"}
