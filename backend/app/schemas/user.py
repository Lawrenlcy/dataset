from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, constr


class UserRole(str, Enum):
    ADMIN = "admin"
    LEADER = "leader"
    USER = "user"


class UserBase(BaseModel):
    phone: constr(min_length=6, max_length=20)  # type: ignore[type-arg]
    nickname: Optional[str] = None


class UserCreate(UserBase):
    password: constr(min_length=6, max_length=50)  # type: ignore[type-arg]


class UserUpdate(BaseModel):
    nickname: Optional[str] = None
    password: Optional[constr(min_length=6, max_length=50)] = None  # type: ignore[type-arg]


class UserRead(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordChange(BaseModel):
    current_password: constr(min_length=6, max_length=50)  # type: ignore[type-arg]
    new_password: constr(min_length=6, max_length=50)  # type: ignore[type-arg]
