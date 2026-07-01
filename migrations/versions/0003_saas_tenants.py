"""SaaS tenant + SSO session tables (MRP-10 / IF IS10).

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "venruk_tenants",
        sa.Column("tenant_id", sa.Text(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("region", sa.Text(), nullable=False, server_default="us-east-1"),
        sa.Column("sso_provider", sa.Text(), nullable=False, server_default=""),
        sa.Column("sso_configured", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("data_residency", sa.Text(), nullable=False, server_default="us"),
        sa.Column("metadata", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
    )
    op.create_table(
        "venruk_sso_sessions",
        sa.Column("subject", sa.Text(), primary_key=True),
        sa.Column("tenant_id", sa.Text(), sa.ForeignKey("venruk_tenants.tenant_id"), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("id_token_hash", sa.Text(), nullable=False),
        sa.Column(
            "authenticated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("venruk_sso_sessions")
    op.drop_table("venruk_tenants")
