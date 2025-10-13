from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.groupbuy import TargetType


class ReviewCreate(BaseModel):
    order_id: int
    target_type: TargetType
    target_id: int
    rating: int = Field(ge=1, le=5)
    content: Optional[str] = Field(default=None, max_length=500)


class ReviewRead(BaseModel):
    id: int
    order_id: int
    target_type: TargetType
    target_id: int
    rating: int
    content: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ReviewStats(BaseModel):
    """评价统计信息"""
    total_count: int
    avg_rating: float
    rating_distribution: dict[str, int]


__all__ = ["ReviewCreate", "ReviewRead", "ReviewStats"]
