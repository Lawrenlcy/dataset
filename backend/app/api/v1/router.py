from fastapi import APIRouter

from app.api.v1 import (
    alerts,
    analytics,
    auth,
    catalog,
    group_events,
    leaders,
    members,
    orders,
    pickup_points,
    pickups,
    reviews,
    scheduler,
    users,
)

router = APIRouter(prefix="/v1")


@router.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


router.include_router(auth.router)
router.include_router(alerts.router)
router.include_router(analytics.router)
router.include_router(catalog.router)
router.include_router(group_events.router)
router.include_router(leaders.router)
router.include_router(members.router)
router.include_router(orders.router)
router.include_router(pickup_points.router)
router.include_router(pickups.router)
router.include_router(reviews.router)
router.include_router(scheduler.router)
router.include_router(users.router)


__all__ = ["router"]
