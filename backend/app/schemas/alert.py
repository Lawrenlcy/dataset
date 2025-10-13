from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.catalog import ProductRead


class AlertRead(BaseModel):
    id: int
    product: Optional[ProductRead] = None
    type: str
    message: str
    handled: bool
    handled_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AlertHandleResponse(BaseModel):
    id: int
    handled: bool
    handled_at: Optional[datetime]


__all__ = ["AlertRead", "AlertHandleResponse"]
