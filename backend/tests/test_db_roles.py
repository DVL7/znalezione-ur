from app.db_roles import APPEND_ONLY_TABLES, grant_app_role


class RecordingConnection:
    """Zapisuje SQL zamiast go wykonywać (prawdziwe uprawnienia sprawdza CI)."""

    def __init__(self, dialect):
        self.dialect = dialect
        self.statements = []

    def execute(self, statement):
        self.statements.append(str(statement))


def test_app_role_cannot_change_audit_log(engine):
    conn = RecordingConnection(engine.dialect)

    grant_app_role(conn, "znalezione_app")

    assert "audit_log" in APPEND_ONLY_TABLES
    assert (
        "REVOKE UPDATE, DELETE, TRUNCATE ON audit_log FROM znalezione_app"
        in conn.statements
    )
    # REVOKE musi być po GRANT ON ALL TABLES, inaczej nic by nie odebrał.
    grant = next(i for i, s in enumerate(conn.statements) if "ON ALL TABLES" in s)
    revoke = next(i for i, s in enumerate(conn.statements) if s.startswith("REVOKE"))
    assert grant < revoke


def test_role_name_is_quoted(engine):
    conn = RecordingConnection(engine.dialect)

    grant_app_role(conn, 'zła"rola')

    assert all('"zła""rola"' in s for s in conn.statements)
