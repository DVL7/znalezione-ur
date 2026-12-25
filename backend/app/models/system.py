from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class AuditLog(Base):
    """Log tylko do dopisywania.

    Rola bazy aplikacji ma na tej tabeli wyłącznie SELECT i INSERT
    (uprawnienia nadaje migrations/env.py, patrz app/db_roles.py).
    """

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
    # Bez klucza obcego: wpis zostaje, nawet gdy konto zostanie usunięte,
    # a log nie wymaga żadnej zmiany (UPDATE) po zapisie.
    actor_id: Mapped[int | None] = mapped_column(index=True)
    action: Mapped[str] = mapped_column(sa.String(64), index=True)
    entity: Mapped[str] = mapped_column(sa.String(64))
    entity_id: Mapped[str | None] = mapped_column(sa.String(64))
    at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), index=True
    )
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default=sa.text("'{}'::jsonb")
    )

    __table_args__ = (sa.Index("ix_audit_log_entity", "entity", "entity_id"),)


class Setting(Base):
    """Ustawienia z panelu admina: retencja zdjęć, limity, wagi dopasowania."""

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(sa.String(64), primary_key=True)
    value: Mapped[Any] = mapped_column(JSONB)
