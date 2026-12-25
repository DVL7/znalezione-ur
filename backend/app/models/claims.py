from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.enums import ClaimStatus, HandoverType, enum_column

MAX_CLAIM_ATTEMPTS = 2


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(
        sa.ForeignKey("found_items.id", ondelete="RESTRICT"), index=True
    )
    user_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    attempt_no: Mapped[int] = mapped_column(sa.SmallInteger)
    status: Mapped[ClaimStatus] = mapped_column(
        enum_column(ClaimStatus, "status"),
        default=ClaimStatus.SUBMITTED,
        server_default=ClaimStatus.SUBMITTED,
        index=True,
    )
    submitted_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    reviewed_by: Mapped[int | None] = mapped_column(
        sa.ForeignKey("users.id", ondelete="RESTRICT")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    # Powód odrzucenia widzi tylko pracownik (SPEC, reguła 5).
    internal_note: Mapped[str | None] = mapped_column(sa.Text)

    answers: Mapped[list["ClaimAnswer"]] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )

    # Reguła prób jest pilnowana w serwisie i dodatkowo w bazie (wymaganie PI):
    # najwyżej dwie próby na parę (użytkownik, przedmiot).
    __table_args__ = (
        sa.CheckConstraint("attempt_no IN (1, 2)", name="attempt_no"),
        sa.UniqueConstraint("item_id", "user_id", "attempt_no"),
        # Cel złożonego klucza obcego z handovers.
        sa.UniqueConstraint("id", "item_id"),
        # Przedmiot ma najwyżej jedno zaakceptowane roszczenie.
        sa.Index(
            "uq_claims_item_id_accepted",
            "item_id",
            unique=True,
            postgresql_where=sa.text("status = 'accepted'"),
        ),
    )


class ClaimAnswer(Base):
    __tablename__ = "claim_answers"

    claim_id: Mapped[int] = mapped_column(
        sa.ForeignKey("claims.id", ondelete="CASCADE"), primary_key=True
    )
    question_id: Mapped[int] = mapped_column(
        sa.ForeignKey("control_questions.id", ondelete="RESTRICT"), primary_key=True
    )
    answer_text: Mapped[str] = mapped_column(sa.String(500))
    # Podpowiedź zgodności (0-1) tylko dla pracownika.
    auto_score: Mapped[float | None]

    claim: Mapped[Claim] = relationship(back_populates="answers")

    __table_args__ = (
        sa.CheckConstraint(
            "auto_score IS NULL OR auto_score BETWEEN 0 AND 1", name="auto_score"
        ),
    )


class Handover(Base):
    __tablename__ = "handovers"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Przedmiot można wydać albo przekazać tylko raz.
    item_id: Mapped[int] = mapped_column(
        sa.ForeignKey("found_items.id", ondelete="RESTRICT"), unique=True
    )
    type: Mapped[HandoverType] = mapped_column(enum_column(HandoverType, "type"))
    claim_id: Mapped[int | None] = mapped_column(unique=True)
    handled_by: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="RESTRICT")
    )
    handled_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    # Pracownik potwierdza sprawdzenie dokumentu, ale nie zapisuje jego numeru.
    id_document_checked: Mapped[bool] = mapped_column(
        default=False, server_default=sa.false()
    )
    notes: Mapped[str | None] = mapped_column(sa.Text)

    __table_args__ = (
        # Roszczenie musi dotyczyć wydawanego przedmiotu.
        sa.ForeignKeyConstraint(
            ["claim_id", "item_id"],
            ["claims.id", "claims.item_id"],
            ondelete="RESTRICT",
        ),
        # Wydanie właścicielowi ma roszczenie, przekazanie staroście nie ma.
        sa.CheckConstraint(
            "(type = 'owner') = (claim_id IS NOT NULL)", name="claim_for_owner"
        ),
        sa.CheckConstraint(
            "type <> 'owner' OR id_document_checked", name="owner_id_checked"
        ),
    )
