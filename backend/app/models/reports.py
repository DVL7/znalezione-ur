from datetime import date, datetime

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.enums import ReportStatus, enum_column
from app.models.items import EMBEDDING_DIM


class LostReport(Base):
    __tablename__ = "lost_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(sa.String(120))
    description: Mapped[str] = mapped_column(sa.Text)
    category_id: Mapped[int | None] = mapped_column(
        sa.ForeignKey("categories.id", ondelete="SET NULL"), index=True
    )
    lost_from: Mapped[date]
    lost_to: Mapped[date]
    building: Mapped[str | None] = mapped_column(sa.String(120))
    photo_path: Mapped[str | None] = mapped_column(sa.String(255))
    status: Mapped[ReportStatus] = mapped_column(
        enum_column(ReportStatus, "status"),
        default=ReportStatus.OPEN,
        server_default=ReportStatus.OPEN,
        index=True,
    )
    # Limit 3 zapisów na dobę: licznik dotyczy dnia edits_date,
    # a serwis zeruje go, gdy zaczyna się nowy dzień.
    edits_today: Mapped[int] = mapped_column(default=0, server_default="0")
    edits_date: Mapped[date | None]
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(EMBEDDING_DIM), deferred=True
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()
    )

    __table_args__ = (
        sa.CheckConstraint("lost_from <= lost_to", name="date_range"),
        sa.CheckConstraint("edits_today >= 0", name="edits_today_non_negative"),
    )


class MatchSuggestion(Base):
    __tablename__ = "match_suggestions"

    report_id: Mapped[int] = mapped_column(
        sa.ForeignKey("lost_reports.id", ondelete="CASCADE"), primary_key=True
    )
    item_id: Mapped[int] = mapped_column(
        sa.ForeignKey("found_items.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    # Wynik widzi tylko pracownik; użytkownik dostaje samą listę.
    score: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    dismissed: Mapped[bool] = mapped_column(default=False, server_default=sa.false())
