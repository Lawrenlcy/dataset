"""
会员系统API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.services.member_service import get_user_member_info, MEMBER_LEVELS


router = APIRouter(prefix="/members", tags=["Members"])


@router.get("/me")
async def my_member_info(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """获取当前用户的会员信息"""
    try:
        info = await get_user_member_info(session, current_user.id)
        return info
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/levels")
async def member_levels():
    """获取所有会员等级定义"""
    return {
        "levels": [
            {
                "level": level,
                "name": info["name"],
                "min_exp": info["min_exp"],
                "discount": float(info["discount"]),
                "discount_rate": f"{(1 - info['discount']) * 100:.0f}%"
            }
            for level, info in MEMBER_LEVELS.items()
        ]
    }
