"""Uprawnienia roli bazy, którą łączy się aplikacja.

Tabele należą do roli migracji (właściciela). Aplikacja łączy się osobną rolą
i dostaje zwykłe GRANT-y: SELECT/INSERT/UPDATE/DELETE na tabelach, ale na
``audit_log`` tylko SELECT i INSERT, więc logu nie da się zmienić ani wyczyścić
nawet z poziomu aplikacji (SPEC, sekcja 4).

Uprawnienia nadaje migrations/env.py po każdym ``alembic upgrade``, także gdy
nie ma nowych migracji. Dzięki temu rolę aplikacji można dodać albo zmienić
później. Gdy aplikacja i migracje używają tej samej roli (np. lokalnie bez
MIGRATION_DATABASE_URL), ten krok jest pomijany.
"""

from sqlalchemy import Connection, inspect, text

APPEND_ONLY_TABLES = ("audit_log",)


def _quote(conn: Connection, name: str) -> str:
    return conn.dialect.identifier_preparer.quote(name)


def role_exists(conn: Connection, role: str) -> bool:
    return bool(
        conn.scalar(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role})
    )


def grant_app_role(conn: Connection, role: str) -> None:
    r = _quote(conn, role)
    statements = [
        f"GRANT USAGE ON SCHEMA public TO {r}",
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {r}",
        f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {r}",
        # Tabele i sekwencje z kolejnych migracji dostaną to samo automatycznie.
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {r}",
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"GRANT USAGE, SELECT ON SEQUENCES TO {r}",
    ]
    for table in APPEND_ONLY_TABLES:
        statements.append(
            f"REVOKE UPDATE, DELETE, TRUNCATE ON {_quote(conn, table)} FROM {r}"
        )
    for statement in statements:
        conn.execute(text(statement))


def sync_app_role(conn: Connection, role: str) -> None:
    """Nadaje uprawnienia, jeśli tabele istnieją (nie ma ich po downgrade base)."""
    if not all(inspect(conn).has_table(table) for table in APPEND_ONLY_TABLES):
        return
    if not role_exists(conn, role):
        raise RuntimeError(
            f"Brak roli bazy {role!r} z DATABASE_URL. Utwórz ją albo usuń "
            "MIGRATION_DATABASE_URL, żeby migracje i aplikacja używały jednej roli."
        )
    grant_app_role(conn, role)


def revoke_app_role(conn: Connection, role: str) -> None:
    r = _quote(conn, role)
    for statement in (
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM {r}",
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"REVOKE USAGE, SELECT ON SEQUENCES FROM {r}",
        f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {r}",
        f"REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {r}",
    ):
        conn.execute(text(statement))
