"""Helper SFWP na tabeli istniejącej tylko w teście (nie trafia do modelu aplikacji)."""

import pytest
from sqlalchemy import String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.errors import ValidationFailedError
from app.listing import ListQuery, ilike_any, paginate


class _SampleBase(DeclarativeBase):
    pass


class Thing(_SampleBase):
    __tablename__ = "sample_things"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    building: Mapped[str | None] = mapped_column(String(10))


NAMES = [
    ("Portfel czarny", "A1"),
    ("Parasol", "A1"),
    ("Klucze", "B2"),
    ("Telefon", None),
    ("Portfel brązowy", "C3"),
    ("Legitymacja 100%", "B2"),
]


@pytest.fixture
def session(db_session, connection):
    _SampleBase.metadata.create_all(connection)  # wycofane razem z testem
    db_session.add_all(Thing(name=n, building=b) for n, b in NAMES)
    db_session.flush()
    return db_session


def run(session, **params):
    return paginate(
        session,
        select(Thing),
        ListQuery(**params),
        sort_fields={"name": Thing.name, "building": Thing.building},
        default_sort="name",
        tiebreaker=Thing.id,
        search=lambda q: ilike_any(q, Thing.name, Thing.building),
    )


def test_first_page_with_default_sort(session):
    result = run(session, per_page=2)

    assert [t.name for t in result.items] == ["Klucze", "Legitymacja 100%"]
    assert (result.page, result.per_page, result.total) == (1, 2, 6)


def test_last_page_and_page_past_the_end(session):
    assert [t.name for t in run(session, per_page=4, page=2).items] == [
        "Portfel czarny",
        "Telefon",
    ]
    past = run(session, per_page=4, page=3)
    assert past.items == [] and past.total == 6


def test_sort_desc_keeps_nulls_last(session):
    result = run(session, sort="building", order="desc")

    assert [t.building for t in result.items] == ["C3", "B2", "B2", "A1", "A1", None]


def test_search_is_case_insensitive_and_counts_matches(session):
    result = run(session, q="  PORTFEL ")

    assert {t.name for t in result.items} == {"Portfel czarny", "Portfel brązowy"}
    assert result.total == 2


def test_search_treats_wildcards_literally(session):
    assert [t.name for t in run(session, q="100%").items] == ["Legitymacja 100%"]
    assert run(session, q="%").total == 1
    assert run(session, q="_").total == 0


def test_blank_q_means_no_search(session):
    assert run(session, q="   ").total == 6


def test_unknown_sort_field_is_rejected(session):
    with pytest.raises(ValidationFailedError) as err:
        run(session, sort="password_hash")

    assert err.value.errors[0].field == "sort"
    assert err.value.errors[0].message == "Dozwolone wartości: name, building."
