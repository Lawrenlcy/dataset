from enum import Enum
from typing import Optional

from sqlalchemy import Boolean, Enum as SAEnum, String
from sqlalchemy.orm import Mapped, mapped_column

from sqlalchemy.orm import relationship

from app.db.base import Base, TableNameMixin, TimestampMixin


class UserRole(str, Enum):
    ADMIN = "admin"
    LEADER = "leader"
    USER = "user"


class User(TableNameMixin, TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nickname: Mapped[Optional[str]] = mapped_column(String(50))
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole, name="user_role"), default=UserRole.USER, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    leader = relationship("Leader", back_populates="user", uselist=False)
    levels = relationship("UserLevel", back_populates="user", cascade="all, delete-orphan")
