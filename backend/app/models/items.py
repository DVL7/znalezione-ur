from datetime import date, datetime

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.enums import ItemStatus, QuestionSource, enum_column

# mmlw-roberta-base zwraca wektory o 768 wymiarach.
EMBEDDING_DIM = 768

# Tylko pola publiczne: wyszukiwarka nie może zdradzać cech tajnych.
# to_tsvector i setweight to funkcje wbudowane, bez własnego kodu w bazie.
SEARCH_TSV = (
    "setweight(to_tsvector('polish', coalesce(public_title, '')), 'A') || "
    "setweight(to_tsvector('polish', coalesce(public_description, '')), 'B') || "
    "setweight(to_tsvector('polish', coalesce(found_building, '')), 'C')"
)


class FoundItem(Base):
    __tablename__ = "found_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Numer ewidencyjny nadaje serwis, np. ZN/2026/0001.
    inventory_no: Mapped[str] = mapped_column(sa.String(32), unique=True)
    category_id: Mapped[int] = mapped_column(
        sa.ForeignKey("categories.id", ondelete="RESTRICT"), index=True
    )
    pickup_point_id: Mapped[int] = mapped_column(
        sa.ForeignKey("pickup_points.id", ondelete="RESTRICT"), index=True
    )
    public_title: Mapped[str] = mapped_column(sa.String(120))
    public_description: Mapped[str] = mapped_column(sa.Text, server_default="")
    found_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    found_building: Mapped[str] = mapped_column(sa.String(120))
    status: Mapped[ItemStatus] = mapped_column(
        enum_column(ItemStatus, "status"),
        default=ItemStatus.PUBLISHED,
        server_default=ItemStatus.PUBLISHED,
        index=True,
    )
    registered_by: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="RESTRICT")
    )
    # found_at + 30 dni, liczone w Pythonie przy zapisie.
    transfer_deadline: Mapped[date] = mapped_column(index=True)
    search_tsv: Mapped[str] = mapped_column(
        TSVECTOR, sa.Computed(SEARCH_TSV, persisted=True), deferred=True
    )
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(EMBEDDING_DIM), deferred=True
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()
    )

    category = relationship("Category")
    pickup_point = relationship("PickupPoint")
    secret: Mapped["ItemSecret | None"] = relationship(
        back_populates="item", cascade="all, delete-orphan", uselist=False
    )
    photos: Mapped[list["ItemPhoto"]] = relationship(
        back_populates="item", cascade="all, delete-orphan", order_by="ItemPhoto.id"
    )
    questions: Mapped[list["ControlQuestion"]] = relationship(
        back_populates="item",
        cascade="all, delete-orphan",
        order_by="ControlQuestion.id",
    )

    __table_args__ = (
        sa.Index("ix_found_items_search_tsv", "search_tsv", postgresql_using="gin"),
    )

    def __repr__(self) -> str:
        return f"<FoundItem {self.id} {self.inventory_no} {self.status}>"


class ItemSecret(Base):
    """Część tajna przedmiotu: nigdy nie trafia do API gościa ani użytkownika."""

    __tablename__ = "item_secrets"

    item_id: Mapped[int] = mapped_column(
        sa.ForeignKey("found_items.id", ondelete="CASCADE"), primary_key=True
    )
    color: Mapped[str | None] = mapped_column(sa.String(40))
    brand: Mapped[str | None] = mapped_column(sa.String(80))
    model: Mapped[str | None] = mapped_column(sa.String(120))
    distinctive_marks: Mapped[str | None] = mapped_column(sa.Text)
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(sa.String(40)), default=list, server_default="{}"
    )
    # Surowa odpowiedź modelu AI, do porównania z poprawkami pracownika.
    extracted_raw: Mapped[dict | None] = mapped_column(JSONB)

    item: Mapped[FoundItem] = relationship(back_populates="secret")


class ItemPhoto(Base):
    __tablename__ = "item_photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(
        sa.ForeignKey("found_items.id", ondelete="CASCADE"), index=True
    )
    # Ścieżka z FileService (StoredFile.path), np. items/<32 hex>.jpg
    path: Mapped[str] = mapped_column(sa.String(255), unique=True)
    width: Mapped[int]
    height: Mapped[int]
    uploaded_by: Mapped[int | None] = mapped_column(
        sa.ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )

    item: Mapped[FoundItem] = relationship(back_populates="photos")

    __table_args__ = (
        sa.CheckConstraint("width > 0 AND height > 0", name="positive_size"),
    )


class ControlQuestion(Base):
    __tablename__ = "control_questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(
        sa.ForeignKey("found_items.id", ondelete="CASCADE"), index=True
    )
    question: Mapped[str] = mapped_column(sa.String(300))
    expected_answer: Mapped[str] = mapped_column(sa.String(300))
    accepted_variants: Mapped[list[str]] = mapped_column(
        ARRAY(sa.String(300)), default=list, server_default="{}"
    )
    source: Mapped[QuestionSource] = mapped_column(
        enum_column(QuestionSource, "source"), default=QuestionSource.MANUAL
    )
    # Roszczenie wymaga co najmniej 3 zatwierdzonych pytań (SPEC, przepływ C).
    approved: Mapped[bool] = mapped_column(default=False, server_default=sa.false())
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )

    item: Mapped[FoundItem] = relationship(back_populates="questions")
