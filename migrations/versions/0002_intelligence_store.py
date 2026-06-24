"""Intelligence store table + tenant RLS (MRP-07 / IF IS5).

Creates ``venruk_scans`` — canonical Postgres intelligence store table used by
``PostgreSQLStore``. Dashboard ORM tables remain in revision 0001.

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "venruk_scans",
        sa.Column("tenant_id", sa.Text(), nullable=False),
        sa.Column("scan_id", sa.Text(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("tenant_id", "scan_id", name=op.f("pk_venruk_scans")),
    )
    op.create_index(
        "idx_venruk_scans_created_at",
        "venruk_scans",
        ["tenant_id", "created_at"],
        unique=False,
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE venruk_scans ENABLE ROW LEVEL SECURITY")
        op.execute(
            """
            CREATE POLICY tenant_isolation ON venruk_scans
            FOR ALL
            USING (tenant_id = current_setting('venruk.tenant_id', true))
            WITH CHECK (tenant_id = current_setting('venruk.tenant_id', true))
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON venruk_scans")
    op.drop_index("idx_venruk_scans_created_at", table_name="venruk_scans")
    op.drop_table("venruk_scans")
