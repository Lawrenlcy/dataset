"""
定时任务管理API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.services.scheduler_service import cleanup_expired_group_events, auto_update_group_success_orders


router = APIRouter(prefix="/scheduler", tags=["Scheduler"])


def _ensure_admin(user: User) -> None:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


@router.post("/cleanup-expired")
async def trigger_cleanup_expired(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    """
    手动触发清理过期拼单任务
    将过期的拼单活动标记为失效，取消相关订单并释放库存
    """
    _ensure_admin(current_user)
    result = await cleanup_expired_group_events(session)
    return {
        "status": "success",
        "message": "Cleanup completed",
        "result": result,
    }


@router.post("/update-group-orders")
async def trigger_update_group_orders(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> dict:
    """
    手动触发成团订单状态更新
    将已成团活动下的待成团订单更新为已成团状态
    """
    _ensure_admin(current_user)
    result = await auto_update_group_success_orders(session)
    return {
        "status": "success",
        "message": "Update completed",
        "result": result,
    }
