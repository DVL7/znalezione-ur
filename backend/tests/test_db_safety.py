import pytest

from tests.db_safety import same_database

WORK = "postgresql+psycopg://znalezione_app:a@localhost:5432/znalezione"


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://znalezione:b@localhost:5432/znalezione",
        "postgresql+psycopg://znalezione:b@localhost/znalezione",
        "postgresql://znalezione:b@127.0.0.1:5432/znalezione",
    ],
)
def test_same_database_despite_different_role_or_notation(url):
    assert same_database(WORK, url)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://znalezione_app:a@localhost:5432/znalezione_test",
        "postgresql+psycopg://znalezione_app:a@localhost:5433/znalezione",
        "postgresql+psycopg://znalezione_app:a@db:5432/znalezione",
    ],
)
def test_other_database_host_or_port_is_different(url):
    assert not same_database(WORK, url)
