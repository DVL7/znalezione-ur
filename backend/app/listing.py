"""Wspólny helper SFWP: sortowanie, filtrowanie, wyszukiwanie i paginacja.

Parametry listy: ``?q=&sort=&order=&page=&per_page=`` plus filtry zasobu.
Odpowiedź: ``{items, page, per_page, total}``.

Użycie w zasobie (np. punkty odbioru)::

    # schemas: zawężamy `sort` do dozwolonych pól, żeby Swagger je pokazał
    class PickupPointQuery(ListQuery):
        sort: Literal["name", "building"] | None = None
        building: str | None = None             # filtr zasobu

    class PickupPointPage(Page[PickupPointOut]):  # nazwana klasa dla Swaggera
        pass

    # serwis: filtry dokłada do zapytania, resztę robi paginate()
    def list_pickup_points(session, query):
        stmt = select(PickupPoint)
        if query.building:
            stmt = stmt.where(PickupPoint.building == query.building)
        return paginate(
            session, stmt, query,
            sort_fields={"name": PickupPoint.name, "building": PickupPoint.building},
            default_sort="name",
            tiebreaker=PickupPoint.id,
            search=lambda q: ilike_any(q, PickupPoint.name, PickupPoint.building),
        )

    # endpoint
    @bp.get("/pickup-points", responses={200: PickupPointPage})
    def list_points(query: PickupPointQuery):
        result = service.list_pickup_points(get_session(), query)
        return PickupPointPage.model_validate(result, from_attributes=True).model_dump()
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.orm import Session

from app.errors import ValidationFailedError

MAX_PER_PAGE = 100


class ListQuery(BaseModel):
    """Wspólne parametry list. Zasób dziedziczy i dokłada swoje filtry."""

    q: str | None = Field(default=None, max_length=200, description="Szukana fraza")
    sort: str | None = Field(default=None, description="Pole sortowania")
    order: Literal["asc", "desc"] = Field(default="asc", description="Kierunek")
    page: int = Field(default=1, ge=1, description="Numer strony (od 1)")
    per_page: int = Field(
        default=20, ge=1, le=MAX_PER_PAGE, description="Liczba wyników na stronie"
    )

    @field_validator("q")
    @classmethod
    def _blank_q_is_none(cls, value: str | None) -> str | None:
        value = value.strip() if value else None
        return value or None


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Odpowiedź listy. W zasobie nazwana podklasa: ``class XPage(Page[XOut])``."""

    items: list[T]
    page: int
    per_page: int
    total: int


@dataclass
class PageResult:
    """Wynik ``paginate``: obiekty ORM i liczniki, przed zamianą na schemat."""

    items: Sequence[Any]
    page: int
    per_page: int
    total: int


def ilike_any(q: str, *columns: ColumnElement[str]) -> ColumnElement[bool]:
    """Warunek „fraza występuje w którejś kolumnie” (bez rozróżniania wielkości liter).

    Znaki ``%`` i ``_`` z frazy są traktowane dosłownie.
    """
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped}%"
    return or_(*(column.ilike(pattern, escape="\\") for column in columns))


def paginate(
    session: Session,
    stmt: Select,
    query: ListQuery,
    *,
    sort_fields: Mapping[str, ColumnElement[Any]],
    default_sort: str,
    tiebreaker: ColumnElement[Any],
    search: Callable[[str], ColumnElement[bool]] | None = None,
) -> PageResult:
    """Wykonuje zapytanie listy z wyszukiwaniem, sortowaniem i paginacją.

    ``stmt`` wybiera jeden model (np. ``select(Item)``) z już nałożonymi filtrami.
    ``tiebreaker`` (zwykle klucz główny) daje stałą kolejność przy równych
    wartościach, więc ten sam rekord nie pojawi się na dwóch stronach.
    """
    sort_key = query.sort or default_sort
    if sort_key not in sort_fields:
        allowed = ", ".join(sort_fields)
        raise ValidationFailedError.for_field("sort", f"Dozwolone wartości: {allowed}.")

    if query.q and search is not None:
        stmt = stmt.where(search(query.q))

    total = session.scalar(
        select(func.count()).select_from(stmt.order_by(None).subquery())
    )

    column = sort_fields[sort_key]
    ordering = column.desc() if query.order == "desc" else column.asc()
    tie = tiebreaker.desc() if query.order == "desc" else tiebreaker.asc()
    items = session.scalars(
        stmt.order_by(ordering.nulls_last(), tie)
        .limit(query.per_page)
        .offset((query.page - 1) * query.per_page)
    ).all()

    return PageResult(
        items=items, page=query.page, per_page=query.per_page, total=total or 0
    )
