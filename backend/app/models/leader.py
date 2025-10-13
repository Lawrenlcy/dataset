from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import Boolean, Enum as SAEnum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TableNameMixin, TimestampMixin


class LeaderStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Leader(TableNameMixin, TimestampMixin, Base):
    __tablename__ = "leaders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(50))
    id_card: Mapped[str] = mapped_column(String(32))
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[LeaderStatus] = mapped_column(
        SAEnum(LeaderStatus, name="leader_status"), default=LeaderStatus.PENDING, nullable=False
    )
    bank_account: Mapped[Optional[str]] = mapped_column(String(64))
    commission_rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), default=Decimal("0.0500"), nullable=False)

    user = relationship("User", back_populates="leader", lazy="joined")
