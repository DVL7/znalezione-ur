"""Endpointy publiczne (gość): ogłoszenia i słowniki. Tylko pola publiczne."""

from flask_openapi3 import APIBlueprint, Tag

bp = APIBlueprint(
    "public",
    __name__,
    url_prefix="/api",
    abp_tags=[Tag(name="public", description="Ogłoszenia i słowniki bez logowania")],
)
