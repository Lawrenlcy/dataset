from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.analytics import SalesSummaryItem
from app.services.analytics_service import sales_last_days


router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _ensure_admin(user: User) -> None:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


@router.get("/sales", response_model=list[SalesSummaryItem])
async def sales_summary(
    days: int = Query(default=7, ge=1, le=30),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[SalesSummaryItem]:
    _ensure_admin(current_user)
    rows = await sales_last_days(session, days=days)
    return [SalesSummaryItem(**row) for row in rows]
