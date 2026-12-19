from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.enums import Role, Theme, enum_column


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Serwis zapisuje e-mail małymi literami, więc zwykłe UNIQUE wystarcza.
    email: Mapped[str] = mapped_column(sa.String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(sa.String(255))
    first_name: Mapped[str] = mapped_column(sa.String(100))
    last_name: Mapped[str] = mapped_column(sa.String(100))
    role: Mapped[Role] = mapped_column(
        enum_column(Role, "role"), default=Role.USER, server_default=Role.USER
    )
    is_active: Mapped[bool] = mapped_column(default=True, server_default=sa.true())
    # Secret jest zapisany już przy /totp/setup, a totp_enabled dopiero
    # po /totp/confirm (do tego czasu secret jest "pending").
    totp_secret: Mapped[str | None] = mapped_column(sa.String(64))
    totp_enabled: Mapped[bool] = mapped_column(default=False, server_default=sa.false())
    # Punkt odbioru pracownika [do ustalenia w SPEC].
    pickup_point_id: Mapped[int | None] = mapped_column(
        sa.ForeignKey("pickup_points.id", ondelete="SET NULL")
    )
    avatar_path: Mapped[str | None] = mapped_column(sa.String(255))
    theme_pref: Mapped[Theme] = mapped_column(
        enum_column(Theme, "theme_pref"),
        default=Theme.SYSTEM,
        server_default=Theme.SYSTEM,
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )

    pickup_point = relationship("PickupPoint")

    __table_args__ = (
        sa.CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    def __repr__(self) -> str:
        return f"<User {self.id} {self.email} {self.role}>"


class TokenBlocklist(Base):
    __tablename__ = "token_blocklist"

    jti: Mapped[str] = mapped_column(sa.String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    revoked_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    # Po tej dacie wpis można usunąć, bo token i tak wygasł.
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # Tylko hash (np. SHA-256), sam token idzie wyłącznie w e-mailu.
    token_hash: Mapped[str] = mapped_column(sa.String(128), unique=True)
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
