from enum import StrEnum

import sqlalchemy as sa


class Role(StrEnum):
    USER = "user"
    STAFF = "staff"
    ADMIN = "admin"


class Theme(StrEnum):
    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"


class ItemStatus(StrEnum):
    PUBLISHED = "published"
    IN_VERIFICATION = "in_verification"
    HANDED_OVER = "handed_over"
    TRANSFERRED = "transferred"


class QuestionSource(StrEnum):
    LLM = "llm"
    TEMPLATE = "template"
    MANUAL = "manual"


class ReportStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"


class ClaimStatus(StrEnum):
    SUBMITTED = "submitted"
    SUPERSEDED = "superseded"
    REJECTED = "rejected"
    ACCEPTED = "accepted"
    WITHDRAWN = "withdrawn"
    CLOSED = "closed"


class HandoverType(StrEnum):
    OWNER = "owner"
    STAROSTA = "starosta"


def enum_column(enum: type[StrEnum], name: str) -> sa.Enum:
    """Kolumna VARCHAR z CHECK zamiast typu ENUM w PostgreSQL.

    Nowa wartość to wtedy zmiana CHECK w migracji, bez ALTER TYPE.
    ``name`` to nazwa ograniczenia (pełna nazwa: ck_<tabela>_<name>).
    """
    return sa.Enum(
        enum,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=max(len(v) for v in enum),
        values_callable=lambda e: [m.value for m in e],
        validate_strings=True,
    )
