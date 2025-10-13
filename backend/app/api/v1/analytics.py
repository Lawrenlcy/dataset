from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.analytics import SalesSummaryItem
from app.services.analytics_service import (
    sales_last_days,
    get_top_selling_products,
    get_category_sales,
    get_sales_trend,
)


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
    """获取销售汇总数据"""
    _ensure_admin(current_user)
    rows = await sales_last_days(session, days=days)
    return [SalesSummaryItem(**row) for row in rows]


@router.get("/top-products")
async def top_products(
    days: int = Query(default=7, ge=1, le=30),
    limit: int = Query(default=10, ge=1, le=50),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[dict]:
    """获取最畅销商品榜单"""
    _ensure_admin(current_user)
    return await get_top_selling_products(session, days=days, limit=limit)


@router.get("/category-sales")
async def category_sales(
    days: int = Query(default=7, ge=1, le=30),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[dict]:
    """按分类统计销量"""
    _ensure_admin(current_user)
    return await get_category_sales(session, days=days)


@router.get("/sales-trend")
async def sales_trend(
    days: int = Query(default=7, ge=1, le=30),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[dict]:
    """获取销售趋势"""
    _ensure_admin(current_user)
    return await get_sales_trend(session, days=days)
