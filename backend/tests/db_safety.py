from sqlalchemy.engine import make_url

LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def _location(url: str) -> tuple[str, int, str | None]:
    parsed = make_url(url)
    host = (parsed.host or "localhost").lower()
    if host in LOOPBACK:
        host = "localhost"
    return host, parsed.port or 5432, parsed.database or parsed.username


def same_database(first: str, second: str) -> bool:
    """Czy oba adresy wskazują tę samą bazę (rola, hasło i sterownik bez znaczenia)."""
    return _location(first) == _location(second)
