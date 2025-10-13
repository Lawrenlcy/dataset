from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Callable, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import settings
from app.db.session import async_session_factory
from app.services.scheduler_jobs import check_inventory_alerts, close_expired_group_events


@asynccontextmanager
async def _session_scope() -> AsyncGenerator:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def _run_job(job_func: Callable, *args, **kwargs) -> None:
    async with _session_scope() as session:
        await job_func(session=session, *args, **kwargs)


def create_scheduler() -> Optional[AsyncIOScheduler]:
    if not settings.scheduler_enabled:
        return None

    scheduler = AsyncIOScheduler(timezone=settings.scheduler_timezone)

    scheduler.add_job(
        lambda: asyncio.create_task(
            _run_job(check_inventory_alerts)
        ),
        trigger=IntervalTrigger(minutes=settings.scheduler_inventory_interval_minutes),
        name="inventory_alerts",
        replace_existing=True,
    )

    scheduler.add_job(
        lambda: asyncio.create_task(
            _run_job(close_expired_group_events)
        ),
        trigger=IntervalTrigger(minutes=settings.scheduler_group_timeout_minutes),
        name="close_expired_groups",
        replace_existing=True,
    )

    return scheduler


__all__ = ["create_scheduler"]
