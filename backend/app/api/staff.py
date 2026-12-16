"""Panel pracownika: znaleziska, zdjęcia, pytania, roszczenia, wydania."""

from flask_openapi3 import APIBlueprint, Tag

from app.api import JWT_SECURITY

bp = APIBlueprint(
    "staff",
    __name__,
    url_prefix="/api/staff",
    abp_tags=[Tag(name="staff", description="Panel pracownika")],
    abp_security=JWT_SECURITY,
)
