from collections.abc import Sequence
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.groupbuy import Alert


async def list_alerts(session: AsyncSession, handled: bool | None = None) -> Sequence[Alert]:
    query = select(Alert).options(selectinload(Alert.product)).order_by(Alert.created_at.desc())
    if handled is not None:
        query = query.where(Alert.handled == handled)
    result = await session.execute(query)
    return result.scalars().all()


async def mark_alert_handled(session: AsyncSession, alert_id: int) -> Alert:
    result = await session.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise ValueError("Alert not found")
    alert.handled = True
    alert.handled_at = func.now()
    await session.flush()
    await session.refresh(alert)
    return alert


__all__ = ["list_alerts", "mark_alert_handled"]
