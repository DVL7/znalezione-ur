import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401  (rejestruje modele w Base.metadata)
from app import create_app
from app.config import Settings, get_settings
from app.db import Base, get_session
from tests.db_safety import same_database


@pytest.fixture(scope="session")
def settings(tmp_path_factory) -> Settings:
    base = get_settings()
    if not base.test_database_url:
        pytest.exit("Brak TEST_DATABASE_URL w .env (wzór w .env.example).", 2)
    for name in ("database_url", "migration_database_url"):
        url = getattr(base, name)
        if url and same_database(base.test_database_url, url):
            # drop_all w fixture engine skasowałby bazę roboczą
            pytest.exit(
                f"TEST_DATABASE_URL musi wskazywać inną bazę niż {name.upper()}.", 2
            )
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
