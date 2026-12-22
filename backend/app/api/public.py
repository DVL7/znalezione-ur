from flask_openapi3 import APIBlueprint, Tag

from app.db import get_session
from app.schemas.items import (
    IdPath,
    ItemListQuery,
    NamedPage,
    NamedQuery,
    PublicItemOut,
    PublicItemPage,
)
from app.services import items

bp = APIBlueprint(
    "public",
    __name__,
    url_prefix="/api",
    abp_tags=[Tag(name="public", description="Ogłoszenia i słowniki bez logowania")],
)


@bp.get(
    "/items",
    summary="Lista opublikowanych ogłoszeń",
    responses={200: PublicItemPage},
)
def list_items(query: ItemListQuery):
    page = items.list_public_items(get_session(), query)
    return page.model_dump(mode="json"), 200


@bp.get(
    "/items/<int:id>",
    summary="Szczegóły ogłoszenia (tylko pola publiczne)",
    responses={200: PublicItemOut},
)
def get_item(path: IdPath):
    item = items.get_public_item(get_session(), path.id)
    return item.model_dump(mode="json"), 200


@bp.get(
    "/categories",
    summary="Aktywne kategorie",
    responses={200: NamedPage},
)
def list_categories(query: NamedQuery):
    page = items.list_categories(get_session(), query)
    return page.model_dump(mode="json"), 200
