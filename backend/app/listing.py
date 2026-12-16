from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.orm import Session

from app.errors import ValidationFailedError

MAX_PER_PAGE = 100


class ListQuery(BaseModel):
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


# W zasobie podklasa z nazwą, np. class ItemPage(Page[ItemOut]), bo Swagger
# źle znosi nazwy typu "Page[ItemOut]".
class Page(BaseModel, Generic[T]):
    items: list[T]
    page: int
    per_page: int
    total: int


@dataclass
class PageResult:
    items: Sequence[Any]
    page: int
    per_page: int
    total: int


def ilike_any(q: str, *columns: ColumnElement[str]) -> ColumnElement[bool]:
    # % i _ wpisane przez użytkownika mają być zwykłymi znakami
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
    # Bez tiebreakera (np. id) przy równych wartościach ten sam rekord
    # może trafić na dwie strony.
    tie = tiebreaker.desc() if query.order == "desc" else tiebreaker.asc()
    items = session.scalars(
        stmt.order_by(ordering.nulls_last(), tie)
        .limit(query.per_page)
        .offset((query.page - 1) * query.per_page)
    ).all()

    return PageResult(
        items=items, page=query.page, per_page=query.per_page, total=total or 0
    )
