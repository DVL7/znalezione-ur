from datetime import datetime, timedelta, timezone

from flask import Flask, Response
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_jwt_identity,
)
from sqlalchemy import select

from app.db import get_session
from app.errors import ForbiddenError, UnauthorizedError, error_response
from app.models import TokenBlocklist, User


def init_jwt(app: Flask) -> JWTManager:
    jwt = JWTManager(app)

    @jwt.token_in_blocklist_loader
    def blocked(_header, payload: dict) -> bool:
        session = get_session()
        user = _user_from_payload(session, payload)
        if user is None or not user.is_active:
            return True
        # Krótki token MFA nie jest tokenem sesji.
        if payload.get("scope") == "mfa":
            return True
        if payload.get("type") == "refresh" and user.refresh_jti != payload.get("jti"):
            return True
        jti = payload.get("jti")
        if not jti:
            return True
        found = session.scalar(select(TokenBlocklist.id).where(TokenBlocklist.jti == jti))
        return found is not None

    @jwt.revoked_token_loader
    def revoked(_header, _payload) -> Response:
        return error_response(401, "Sesja została unieważniona. Zaloguj się ponownie.")

    @jwt.expired_token_loader
    def expired(_header, _payload) -> Response:
        return error_response(401, "Sesja wygasła. Zaloguj się ponownie.")

    @jwt.invalid_token_loader
    def invalid(reason: str) -> Response:
        if "CSRF" in reason:
            return error_response(401, "Brak tokenu CSRF.")
        return error_response(401, "Musisz się zalogować.")

    @jwt.unauthorized_loader
    def missing(_reason: str) -> Response:
        return error_response(401, "Musisz się zalogować.")

    return jwt


def _user_from_payload(session, payload: dict) -> User | None:
    raw = payload.get("sub")
    try:
        user_id = int(raw)
    except (TypeError, ValueError):
        return None
    return session.get(User, user_id)


def current_user() -> User:
    raw = get_jwt_identity()
    try:
        user_id = int(raw)
    except (TypeError, ValueError):
        raise UnauthorizedError() from None
    user = get_session().get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError()
    return user


def require_role(*roles: str) -> User:
    user = current_user()
    if user.role not in roles:
        raise ForbiddenError()
    return user


def issue_session(user: User) -> tuple[str, str]:
    access = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role},
    )
    refresh = create_refresh_token(
        identity=str(user.id),
        additional_claims={"role": user.role},
    )
    user.refresh_jti = decode_token(refresh)["jti"]
    return access, refresh


def issue_mfa_token(user: User) -> str:
    return create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "scope": "mfa"},
        expires_delta=timedelta(minutes=5),
    )


def revoke_jti(jti: str, user_id: int, expires_at: datetime) -> None:
    session = get_session()
    exists = session.scalar(select(TokenBlocklist.id).where(TokenBlocklist.jti == jti))
    if exists is not None:
        return
    session.add(
        TokenBlocklist(
            jti=jti,
            user_id=user_id,
            expires_at=expires_at,
            revoked_at=datetime.now(timezone.utc),
        )
    )


def expires_from_claim(exp: int) -> datetime:
    return datetime.fromtimestamp(exp, tz=timezone.utc)
