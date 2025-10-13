from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewRead
from app.services.review_service import (
    create_review,
    list_reviews_by_leader,
    list_reviews_by_product,
)


router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", response_model=ReviewRead, status_code=status.HTTP_201_CREATED)
async def submit_review(
    payload: ReviewCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> ReviewRead:
    try:
        review = await create_review(
            session,
            user_id=current_user.id,
            order_id=payload.order_id,
            target_type=payload.target_type,
            rating=payload.rating,
            content=payload.content,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ReviewRead.model_validate(review)


@router.get("", response_model=list[ReviewRead])
async def list_reviews(
    product_id: int | None = Query(default=None),
    leader_id: int | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
) -> list[ReviewRead]:
    if product_id is None and leader_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Specify product_id or leader_id")
    if product_id is not None and leader_id is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Choose one target")

    if product_id is not None:
        reviews = await list_reviews_by_product(session, product_id)
    else:
        reviews = await list_reviews_by_leader(session, leader_id)  # type: ignore[arg-type]

    return [ReviewRead.model_validate(item) for item in reviews]
