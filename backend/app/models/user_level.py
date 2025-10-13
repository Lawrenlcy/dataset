from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TableNameMixin


class LevelRule(TableNameMixin, Base):
    __tablename__ = "level_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    level_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    min_amount: Mapped[float] = mapped_column(nullable=False)
    discount_rate: Mapped[float] = mapped_column(nullable=False)


class UserLevel(TableNameMixin, Base):
    __tablename__ = "user_levels"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    level_code: Mapped[str] = mapped_column(
        String(20), ForeignKey("level_rules.level_code", ondelete="RESTRICT", onupdate="CASCADE"), nullable=False
    )
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user = relationship("User", back_populates="levels")
    rule = relationship("LevelRule", primaryjoin="UserLevel.level_code==LevelRule.level_code", viewonly=True)
