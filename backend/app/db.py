"""Baza danych: model bazowy, silnik i sesja na czas jednego żądania.

Modele dziedziczą po ``Base``. Endpoint pobiera sesję przez ``get_session()``
i przekazuje ją do serwisu; serwis robi ``commit()`` po zmianach. Sesja jest
zamykana na końcu żądania, a niezatwierdzone zmiany są wtedy wycofywane.
"""

from flask import Flask, current_app, g
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Stałe nazwy indeksów i ograniczeń, żeby migracje Alembica były powtarzalne.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def init_db(app: Flask, database_url: str) -> None:
    # Silnik łączy się z bazą dopiero przy pierwszym zapytaniu.
    engine = create_engine(database_url, pool_pre_ping=True)
    app.extensions["db_engine"] = engine
    app.extensions["db_sessionmaker"] = sessionmaker(
        bind=engine, expire_on_commit=False
    )
    app.teardown_appcontext(_close_session)


def get_session() -> Session:
    """Sesja bieżącego żądania (jedna na żądanie, tworzona przy pierwszym użyciu)."""
    if "db_session" not in g:
        g.db_session = current_app.extensions["db_sessionmaker"]()
    return g.db_session


def _close_session(_exc: BaseException | None) -> None:
    session = g.pop("db_session", None)
    if session is not None:
        session.close()
