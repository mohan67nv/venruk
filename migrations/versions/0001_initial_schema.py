"""Initial schema — scans, findings, scores tables.

Creates all three tables that power the CodeCTO Enterprise Dashboard:

  scans    — one row per scan run (project, timestamp, duration, file counts)
  findings — one row per security/quality finding (linked to a scan)
  scores   — one row per scan (security, quality, architecture, overall scores)

Revision ID: 0001
Revises: —
Create Date: 2026-06-23

Notes
-----
* ``scans.id`` is a short hex scan_id string (8 chars), not a UUID.
* ``findings.id`` is the finding fingerprint hash (also a string).
* ``scores.scan_id`` has a UNIQUE constraint to enforce one score-card per scan.
* All timestamp columns are TIMESTAMPTZ (timezone-aware) on Postgres, DATETIME
  on SQLite — SQLAlchemy's ``DateTime(timezone=True)`` handles both.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # ── scans ──────────────────────────────────────────────────────────────────
    op.create_table(
        "scans",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("project_name", sa.String(), nullable=True),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("files_scanned", sa.Integer(), nullable=True),
        sa.Column("lines_scanned", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_scans")),
    )
    op.create_index(
        op.f("ix_scans_project_name"),
        "scans",
        ["project_name"],
        unique=False,
    )

    # ── findings ───────────────────────────────────────────────────────────────
    op.create_table(
        "findings",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("scan_id", sa.String(), nullable=True),
        sa.Column("finding_id", sa.String(), nullable=True),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("severity", sa.String(), nullable=True),
        sa.Column("category", sa.String(), nullable=True),
        sa.Column("confidence", sa.String(), nullable=True),
        sa.Column("file_path", sa.String(), nullable=True),
        sa.Column("start_line", sa.Integer(), nullable=True),
        sa.Column("rule_id", sa.String(), nullable=True),
        sa.Column("scanner", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_findings")),
    )
    op.create_index(
        op.f("ix_findings_scan_id"),
        "findings",
        ["scan_id"],
        unique=False,
    )

    # ── scores ─────────────────────────────────────────────────────────────────
    op.create_table(
        "scores",
        sa.Column(
            "id",
            sa.Integer(),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("scan_id", sa.String(), nullable=True),
        sa.Column("security_score", sa.Float(), nullable=True),
        sa.Column("quality_score", sa.Float(), nullable=True),
        sa.Column("maintainability_score", sa.Float(), nullable=True),
        sa.Column("architecture_score", sa.Float(), nullable=True),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("grade", sa.String(length=2), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_scores")),
        sa.UniqueConstraint("scan_id", name=op.f("uq_scores_scan_id")),
    )


def downgrade() -> None:
    op.drop_table("scores")
    op.drop_index(op.f("ix_findings_scan_id"), table_name="findings")
    op.drop_table("findings")
    op.drop_index(op.f("ix_scans_project_name"), table_name="scans")
    op.drop_table("scans")
