from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ProductStatus(str, Enum):
    ON = "on"
    OFF = "off"


class CategoryBase(BaseModel):
    name: str
    parent_id: Optional[int] = Field(default=None, ge=0)
    sort: int = 0
    is_active: bool = True


class CategoryRead(CategoryBase):
    id: int

    class Config:
        from_attributes = True


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    parent_id: Optional[int] = Field(default=None, ge=0)
    sort: Optional[int] = None
    is_active: Optional[bool] = None


class ProductBase(BaseModel):
    name: str
    category_id: Optional[int]
    cover_url: Optional[str]
    price: Decimal
    group_price: Decimal
    status: ProductStatus = ProductStatus.ON


class ProductRead(ProductBase):
    id: int
    leader_id: Optional[int] = None

    class Config:
        from_attributes = True


class ProductCreate(ProductBase):
    stock: int = Field(ge=0)
    low_threshold: int = Field(default=10, ge=0)


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category_id: Optional[int] = None
    cover_url: Optional[str] = None
    price: Optional[Decimal] = None
    group_price: Optional[Decimal] = None
    status: Optional[ProductStatus] = None
    stock: Optional[int] = Field(default=None, ge=0)
    low_threshold: Optional[int] = Field(default=None, ge=0)


class InventoryRead(BaseModel):
    product_id: int
    stock: int
    low_threshold: int
    locked_qty: int

    class Config:
        from_attributes = True


class ProductListItem(ProductRead):
    inventory: InventoryRead | None = None
