from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.accounts import User
from app.models.catalog import Category


class LostReport(Base):
    __tablename__ = "lost_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), default=None)
    lost_from: Mapped[date] = mapped_column(Date)
    lost_to: Mapped[date] = mapped_column(Date)
    building: Mapped[str] = mapped_column(String(200))
    photo_path: Mapped[str | None] = mapped_column(String(80), default=None)
    status: Mapped[str] = mapped_column(String(32), default="open")
    edits_today: Mapped[int] = mapped_column(Integer, default=0)
    edits_on: Mapped[date | None] = mapped_column(Date, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now().astimezone(),
    )

    owner: Mapped[User] = relationship()
    category: Mapped[Category | None] = relationship()
