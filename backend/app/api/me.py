"""Zasoby zalogowanego użytkownika: profil, TOTP, zgłoszenia zgub, roszczenia."""

from flask_openapi3 import APIBlueprint, Tag

from app.api import JWT_SECURITY

bp = APIBlueprint(
    "me",
    __name__,
    url_prefix="/api/me",
    abp_tags=[Tag(name="me", description="Panel zalogowanego użytkownika")],
    abp_security=JWT_SECURITY,
)
