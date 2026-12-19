import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401  (rejestruje modele w Base.metadata)
from app import create_app
from app.config import Settings, get_settings
from app.db import Base, get_session


@pytest.fixture(scope="session")
def settings(tmp_path_factory) -> Settings:
    base = get_settings()
    if not base.test_database_url:
        pytest.exit("Brak TEST_DATABASE_URL w .env (wzór w .env.example).", 2)
    if make_url(base.test_database_url) == make_url(base.database_url):
        # drop_all w fixture engine skasowałby bazę roboczą
        pytest.exit("TEST_DATABASE_URL musi wskazywać inną bazę niż DATABASE_URL.", 2)
    return base.model_copy(
        update={
            "database_url": base.test_database_url,
            "testing": True,
            "upload_dir": tmp_path_factory.mktemp("uploads"),
        }
    )


@pytest.fixture(scope="session")
def engine(settings):
    engine = create_engine(settings.database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def connection(engine):
    with engine.connect() as conn:
        transaction = conn.begin()
        yield conn
        transaction.rollback()


@pytest.fixture
def app(settings, connection):
    app = create_app(settings)
    # Każdy test działa w transakcji wycofywanej na końcu; commit() w serwisie
    # zapisuje tylko savepoint, więc testy nie widzą swoich danych nawzajem.
    app.extensions["db_sessionmaker"] = sessionmaker(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    yield app
    app.extensions["db_engine"].dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db_session(app):
    with app.app_context():
        yield get_session()
