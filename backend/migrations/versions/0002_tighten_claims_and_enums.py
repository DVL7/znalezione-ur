"""tighten claims, handovers and enum columns

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (tabela, kolumna, długość w 0001)
ENUM_COLUMNS = (
    ("users", "role", 5),
    ("users", "theme_pref", 6),
    ("found_items", "status", 15),
    ("lost_reports", "status", 6),
    ("control_questions", "source", 8),
    ("claims", "status", 10),
    ("handovers", "type", 8),
)


def upgrade() -> None:
    for table, column, length in ENUM_COLUMNS:
        op.alter_column(
            table,
            column,
            existing_type=sa.String(length),
            type_=sa.String(32),
            existing_nullable=False,
        )

    op.create_index(
        "uq_claims_item_id_accepted",
        "claims",
        ["item_id"],
        unique=True,
        postgresql_where=sa.text("status = 'accepted'"),
    )
    op.create_unique_constraint(
        op.f("uq_claims_id_item_id"), "claims", ["id", "item_id"]
    )
    op.drop_constraint(
        op.f("fk_handovers_claim_id_claims"), "handovers", type_="foreignkey"
    )
    op.create_foreign_key(
        op.f("fk_handovers_claim_id_claims"),
        "handovers",
        "claims",
        ["claim_id", "item_id"],
        ["id", "item_id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_handovers_claim_id_claims"), "handovers", type_="foreignkey"
    )
    op.create_foreign_key(
        op.f("fk_handovers_claim_id_claims"),
        "handovers",
        "claims",
        ["claim_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.drop_constraint(op.f("uq_claims_id_item_id"), "claims", type_="unique")
    op.drop_index("uq_claims_item_id_accepted", table_name="claims")

    for table, column, length in ENUM_COLUMNS:
        op.alter_column(
            table,
            column,
            existing_type=sa.String(32),
            type_=sa.String(length),
            existing_nullable=False,
        )
