from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.alert import AlertHandleResponse, AlertRead
from app.schemas.catalog import ProductRead
from app.services.alert_service import list_alerts, mark_alert_handled
from app.services.audit_service import log_action


router = APIRouter(prefix="/alerts", tags=["Alerts"])


def _ensure_admin(user: User) -> None:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


@router.get("", response_model=list[AlertRead])
async def alerts(
    handled: bool | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    _ensure_admin(current_user)
    alerts_list = await list_alerts(session, handled)
    response: list[AlertRead] = []
    for alert in alerts_list:
        product = ProductRead.model_validate(alert.product) if alert.product else None
        response.append(
            AlertRead(
                id=alert.id,
                product=product,
                type=alert.type,
                message=alert.message,
                handled=alert.handled,
                handled_at=alert.handled_at,
                created_at=alert.created_at,
            )
        )
    return response


@router.post("/{alert_id}/handle", response_model=AlertHandleResponse)
async def handle_alert(
    alert_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    _ensure_admin(current_user)
    try:
        alert = await mark_alert_handled(session, alert_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await log_action(
        session,
        actor_id=current_user.id,
        action="alert_handled",
        entity="alert",
        entity_id=alert.id,
        payload={"handled": alert.handled},
    )
    return AlertHandleResponse(id=alert.id, handled=alert.handled, handled_at=alert.handled_at)
