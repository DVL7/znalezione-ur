import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class PickupPoint(Base):
    __tablename__ = "pickup_points"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(sa.String(120), unique=True)
    building: Mapped[str] = mapped_column(sa.String(120))
    opening_hours: Mapped[str | None] = mapped_column(sa.String(255))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=sa.true())


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(sa.String(80), unique=True)
    # Lista szablonów pytań kontrolnych, np.
    # [{"question": "Jaki kolor ma etui?", "hint": "kolor"}]
    question_templates: Mapped[list[dict]] = mapped_column(
        JSONB, default=list, server_default=sa.text("'[]'::jsonb")
    )
    is_active: Mapped[bool] = mapped_column(default=True, server_default=sa.true())
