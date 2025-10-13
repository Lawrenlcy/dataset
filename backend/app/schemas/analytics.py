from decimal import Decimal

from pydantic import BaseModel


class SalesSummaryItem(BaseModel):
    date: str
    orders: int
    amount: Decimal


__all__ = ["SalesSummaryItem"]
