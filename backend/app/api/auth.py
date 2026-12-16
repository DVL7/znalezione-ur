"""Rejestracja, logowanie (z TOTP), odświeżanie tokenu, reset hasła (T07–T09)."""

from flask_openapi3 import APIBlueprint, Tag

bp = APIBlueprint(
    "auth",
    __name__,
    url_prefix="/api/auth",
    abp_tags=[Tag(name="auth", description="Logowanie i konta")],
)
