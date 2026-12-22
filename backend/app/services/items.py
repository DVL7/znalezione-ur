from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import NotFoundError
from app.listing import ilike_any, paginate
from app.models.catalog import Category, FoundItem
from app.schemas.items import (
    ItemListQuery,
    NamedPage,
    NamedQuery,
    NamedRef,
    PublicItemOut,
    PublicItemPage,
)

PUBLIC_STATUS = "published"


def _public_items_stmt():
    return (
        select(FoundItem)
        .where(FoundItem.status == PUBLIC_STATUS)
        .options(
            selectinload(FoundItem.category),
            selectinload(FoundItem.pickup_point),
        )
    )


def _to_public(item: FoundItem) -> PublicItemOut:
    return PublicItemOut(
        id=item.id,
        title=item.public_title,
        description=item.public_description,
        found_at=item.found_at,
        found_building=item.found_building,
        category=NamedRef(id=item.category.id, name=item.category.name),
        collection_point=NamedRef(
            id=item.pickup_point.id, name=item.pickup_point.name
        ),
    )


def list_public_items(session: Session, query: ItemListQuery) -> PublicItemPage:
    stmt = _public_items_stmt()
    if query.category_id is not None:
        stmt = stmt.where(FoundItem.category_id == query.category_id)
    if query.found_from is not None:
        stmt = stmt.where(FoundItem.found_at >= query.found_from)
    if query.found_to is not None:
        stmt = stmt.where(FoundItem.found_at <= query.found_to)

    result = paginate(
        session,
        stmt,
        query,
        sort_fields={
            "found_at": FoundItem.found_at,
            "title": FoundItem.public_title,
            "id": FoundItem.id,
        },
        default_sort="found_at",
        tiebreaker=FoundItem.id,
        search=lambda q: ilike_any(
            q, FoundItem.public_title, FoundItem.public_description
        ),
    )
    return PublicItemPage(
        items=[_to_public(item) for item in result.items],
        page=result.page,
        per_page=result.per_page,
        total=result.total,
    )


def get_public_item(session: Session, item_id: int) -> PublicItemOut:
    item = session.scalar(_public_items_stmt().where(FoundItem.id == item_id))
    if item is None:
        raise NotFoundError("Nie znaleziono przedmiotu.")
    return _to_public(item)


def list_categories(session: Session, query: NamedQuery) -> NamedPage:
    stmt = select(Category).where(Category.is_active.is_(True))
    result = paginate(
        session,
        stmt,
        query,
        sort_fields={"name": Category.name, "id": Category.id},
        default_sort="name",
        tiebreaker=Category.id,
        search=lambda q: ilike_any(q, Category.name),
    )
    return NamedPage(
        items=[NamedRef(id=c.id, name=c.name) for c in result.items],
        page=result.page,
        per_page=result.per_page,
        total=result.total,
    )
