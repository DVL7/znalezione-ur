"""Panel administratora: użytkownicy, słowniki, ustawienia, audyt, raporty."""

from flask_openapi3 import APIBlueprint, Tag

from app.api import JWT_SECURITY

bp = APIBlueprint(
    "admin",
    __name__,
    url_prefix="/api/admin",
    abp_tags=[Tag(name="admin", description="Panel administratora")],
    abp_security=JWT_SECURITY,
)
