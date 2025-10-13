from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.groupbuy import AuditLog


async def log_action(
    session: AsyncSession,
    *,
    actor_id: Optional[int],
    action: str,
    entity: str,
    entity_id: int,
    payload: Optional[dict[str, Any]] = None,
) -> AuditLog:
    audit = AuditLog(
        actor_id=actor_id,
        action=action,
        entity=entity,
        entity_id=entity_id,
        payload=payload,
    )
    session.add(audit)
    await session.flush()
    await session.refresh(audit)
    return audit


__all__ = ["log_action"]
