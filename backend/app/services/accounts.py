import hashlib
import re
import smtplib
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from flask import current_app
from flask_jwt_extended import decode_token
from flask_jwt_extended.exceptions import JWTDecodeError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import get_session
from app.errors import BadRequestError, ConflictError, UnauthorizedError, ValidationFailedError
from app.models import PasswordResetToken, User
from app.schemas.auth import (
    ForgotIn,
    LoginIn,
    LoginOut,
    RegisterIn,
    ResetIn,
    TotpIn,
    UserOut,
)
from app.security import expires_from_claim, issue_mfa_token, issue_session, revoke_jti

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_ph = PasswordHasher()


@lru_cache
def _dummy_hash() -> str:
    return _ph.hash("dummy-password")


def user_out(user: User) -> UserOut:
    name = " ".join(part for part in (user.first_name, user.last_name) if part)
    theme = user.theme_pref if user.theme_pref in ("light", "dark") else "light"
    return UserOut(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        name=name,
        role=user.role,
        theme=theme,
    )


def register_user(data: RegisterIn) -> User:
    email = data.email.lower()
    if _EMAIL.fullmatch(email) is None:
        raise ValidationFailedError.for_field("email", "Niepoprawny adres e-mail.")
    if data.password_confirmation is not None and data.password_confirmation != data.password:
        raise ValidationFailedError.for_field(
            "password_confirmation", "Hasła nie są identyczne."
        )
    first_name, last_name = _split_name(data.name)
    session = get_session()
    user = User(
        email=email,
        password_hash=_ph.hash(data.password),
        first_name=first_name,
        last_name=last_name,
        role="user",
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ConflictError("Konto z tym adresem e-mail już istnieje.") from None
    return user


def login_user(data: LoginIn) -> tuple[LoginOut, str | None]:
    email = data.email.lower()
    user = get_session().scalar(select(User).where(User.email == email))
    password_ok = _password_ok(user, data.password)
    if user is None or not user.is_active or not password_ok:
        raise UnauthorizedError("Nieprawidłowy e-mail lub hasło.")
    if user.totp_enabled:
        return LoginOut(totp_required=True, mfa_token=issue_mfa_token(user)), None
    return _start_session(user)


def login_totp(data: TotpIn) -> tuple[LoginOut, str]:
    import pyotp

    try:
        decoded = decode_token(data.mfa_token)
    except JWTDecodeError:
        raise UnauthorizedError("Token logowania jest nieprawidłowy.") from None
    if decoded.get("scope") != "mfa":
        raise UnauthorizedError("Token logowania jest nieprawidłowy.")
    try:
        user_id = int(decoded["sub"])
    except (KeyError, TypeError, ValueError):
        raise UnauthorizedError("Token logowania jest nieprawidłowy.") from None
    user = get_session().get(User, user_id)
    if (
        user is None
        or not user.is_active
        or not user.totp_enabled
        or not user.totp_secret
        or not pyotp.TOTP(user.totp_secret).verify(data.code, valid_window=1)
    ):
        raise UnauthorizedError("Nieprawidłowy kod TOTP.")
    return _start_session(user)


def refresh_session(user: User, old_jti: str, old_exp: int) -> tuple[str, str]:
    revoke_jti(old_jti, user.id, expires_from_claim(old_exp))
    access, refresh = issue_session(user)
    get_session().commit()
    return access, refresh


def logout_user(user: User, access_jti: str, access_exp: int) -> None:
    session = get_session()
    revoke_jti(access_jti, user.id, expires_from_claim(access_exp))
    if user.refresh_jti:
        revoke_jti(
            user.refresh_jti,
            user.id,
            datetime.now(timezone.utc) + timedelta(days=7),
        )
        user.refresh_jti = None
    session.commit()


def request_password_reset(data: ForgotIn) -> None:
    email = data.email.lower()
    if _EMAIL.fullmatch(email) is None:
        return
    session = get_session()
    user = session.scalar(select(User).where(User.email == email, User.is_active.is_(True)))
    if user is None:
        return
    raw = _new_reset_token(session, user)
    session.commit()
    _send_reset_mail(user.email, raw)


def reset_password(data: ResetIn) -> None:
    session = get_session()
    token_hash = hashlib.sha256(data.token.encode()).hexdigest()
    row = session.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    now = datetime.now(timezone.utc)
    if row is None or row.used_at is not None or row.expires_at < now:
        raise BadRequestError("Link jest nieprawidłowy lub wygasł.")
    user = session.get(User, row.user_id)
    if user is None or not user.is_active:
        raise BadRequestError("Link jest nieprawidłowy lub wygasł.")
    user.password_hash = _ph.hash(data.new_password)
    row.used_at = now
    if user.refresh_jti:
        revoke_jti(user.refresh_jti, user.id, now + timedelta(days=7))
        user.refresh_jti = None
    session.commit()


def update_profile(user: User, theme: str | None, first_name: str | None, last_name: str | None) -> User:
    if theme is not None:
        user.theme_pref = theme
    if first_name is not None:
        user.first_name = first_name
    if last_name is not None:
        user.last_name = last_name
    get_session().commit()
    return user


def _start_session(user: User) -> tuple[LoginOut, str]:
    access, refresh = issue_session(user)
    get_session().commit()
    return LoginOut(access_token=access, user=user_out(user)), refresh


def _password_ok(user: User | None, password: str) -> bool:
    stored = user.password_hash if user is not None else _dummy_hash()
    try:
        return _ph.verify(stored, password)
    except VerificationError:
        return False


def _split_name(name: str) -> tuple[str, str]:
    parts = name.split()
    if not parts:
        raise ValidationFailedError.for_field("name", "To pole jest wymagane.")
    first_name, last_name = parts[0], " ".join(parts[1:])
    if len(first_name) > 100 or len(last_name) > 100:
        raise ValidationFailedError.for_field("name", "Imię i nazwisko są za długie.")
    return first_name, last_name


def _new_reset_token(session, user: User) -> str:
    import secrets

    raw = secrets.token_urlsafe(32)
    session.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hashlib.sha256(raw.encode()).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
    )
    return raw


def _send_reset_mail(email: str, raw_token: str) -> None:
    settings = current_app.extensions["settings"]
    if settings.testing:
        return
    link = f"{settings.frontend_url.rstrip('/')}/reset?token={raw_token}"
    message = (
        f"From: {settings.mail_from}\r\n"
        f"To: {email}\r\n"
        "Subject: Reset hasla ZnalezioneUR\r\n"
        "\r\n"
        f"Aby ustawic nowe haslo, otworz: {link}\r\n"
    )
    try:
        with smtplib.SMTP(settings.mail_server, settings.mail_port, timeout=3) as smtp:
            smtp.sendmail(settings.mail_from, [email], message.encode("utf-8"))
    except OSError:
        return
