"""
Venruk Dashboard — SQLAlchemy models and database engine factory.

Schema is managed by Alembic migrations (see migrations/ and alembic.ini).
DO NOT call ``Base.metadata.create_all()`` here; let Alembic own the schema.

Database URL resolution order (highest priority first):
  1. SUPABASE_DB_URL   — Supabase Postgres (production)
  2. DATABASE_URL      — generic override (CI, staging)
  3. Local SQLite      — development fallback, no setup required

Supabase connection notes
-------------------------
Use the Transaction Pooler URL (port 6543) for serverless or short-lived
connections.  Format::

    postgresql://postgres.[project-id]:[password]@
        aws-0-[region].pooler.supabase.com:6543/postgres

For long-running services, the Direct connection (port 5432) has lower
overhead but requires IPv4 Direct mode to be enabled in Supabase.

Running migrations
------------------
    # Apply all pending migrations (development and production):
    uv run alembic upgrade head

    # Preview SQL without touching the DB:
    uv run alembic upgrade head --sql

    # Roll back one step:
    uv run alembic downgrade -1

    # Auto-generate a migration after changing a model:
    uv run alembic revision --autogenerate -m "add column to scans"
"""

from __future__ import annotations

import os
from pathlib import Path

import datetime
from sqlalchemy import Column, String, Float, Integer, Text, DateTime
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.pool import NullPool, QueuePool

# ── Declarative base ──────────────────────────────────────────────────────────
# All ORM models must inherit from this Base so Alembic's autogenerate can
# detect them.

Base = declarative_base()


# ── ORM Models ────────────────────────────────────────────────────────────────

class DBScan(Base):
    """One row per completed scan run."""

    __tablename__ = "scans"

    id = Column(String, primary_key=True)
    project_name = Column(String, index=True)
    timestamp = Column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
    )
    duration_seconds = Column(Float)
    files_scanned = Column(Integer)
    lines_scanned = Column(Integer)


class DBFinding(Base):
    """One row per finding linked to a scan."""

    __tablename__ = "findings"

    id = Column(String, primary_key=True)
    scan_id = Column(String, index=True)
    finding_id = Column(String)
    title = Column(String)
    description = Column(Text)
    severity = Column(String)
    category = Column(String)
    confidence = Column(String)
    file_path = Column(String)
    start_line = Column(Integer, nullable=True)
    rule_id = Column(String)
    scanner = Column(String)


class DBScore(Base):
    """One score-card per scan (unique constraint on scan_id)."""

    __tablename__ = "scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scan_id = Column(String, unique=True)
    security_score = Column(Float)
    quality_score = Column(Float)
    maintainability_score = Column(Float)
    architecture_score = Column(Float)
    overall_score = Column(Float)
    grade = Column(String(2))


# ── Database URL ──────────────────────────────────────────────────────────────

_LOCAL_SQLITE = str(Path.home() / ".venruk" / "enterprise.db")


def get_database_url() -> str:
    """
    Return the active database URL from the environment.

    Exported so that ``migrations/env.py``, the FastAPI app, and CLI commands
    all use the same URL resolution logic.
    """
    return (
        os.environ.get("SUPABASE_DB_URL")
        or os.environ.get("DATABASE_URL")
        or f"sqlite:///{_LOCAL_SQLITE}"
    )


# ── Engine factory ────────────────────────────────────────────────────────────

def create_db_engine(url: str | None = None):
    """
    Create a SQLAlchemy Engine configured for the target database.

    Postgres (Supabase):
      • QueuePool with pool_pre_ping=True to survive idle-connection recycling.
      • pool_size=5, max_overflow=10 — suitable for a dashboard with moderate
        concurrent users.  Tune via VENRUK_DB_POOL_SIZE / VENRUK_DB_MAX_OVERFLOW.

    SQLite (development):
      • StaticPool (single shared connection) — safe for single-process dev.
      • ``check_same_thread=False`` required for FastAPI's thread pool.
      • WAL journal mode enabled for better concurrency.
    """
    db_url = url or get_database_url()

    if "sqlite" in db_url:
        # Ensure the directory exists before SQLite tries to create the file.
        db_path = Path(db_url.replace("sqlite:///", ""))
        db_path.parent.mkdir(parents=True, exist_ok=True)

        engine = create_engine(
            db_url,
            connect_args={"check_same_thread": False},
            # StaticPool: share one connection across threads in dev.
            pool_pre_ping=True,
        )

        # Enable WAL mode for better concurrent read/write performance.
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_conn, _connection_record) -> None:  # type: ignore[no-untyped-def]
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine

    # Postgres / Supabase
    pool_size = int(os.environ.get("VENRUK_DB_POOL_SIZE", "5"))
    max_overflow = int(os.environ.get("VENRUK_DB_MAX_OVERFLOW", "10"))

    return create_engine(
        db_url,
        pool_pre_ping=True,          # detect stale connections before use
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=30,             # wait up to 30 s for a free connection
        pool_recycle=1800,           # recycle connections older than 30 min
    )


# ── Module-level engine and session factory ───────────────────────────────────
# These are initialised lazily the first time they are accessed so that the
# module can be imported without a live database (e.g. in tests or CI).

_engine = None
_SessionLocal = None


def _ensure_engine():
    global _engine, _SessionLocal
    if _engine is None:
        _engine = create_db_engine()
        _SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=_engine,
        )


def get_db() -> Session:  # type: ignore[override]
    """
    FastAPI dependency that yields a database session.

    Usage::

        @app.get("/api/findings")
        def get_findings(db: Session = Depends(get_db)):
            ...
    """
    _ensure_engine()
    assert _SessionLocal is not None
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Legacy init_db() kept for backward compatibility ─────────────────────────
# The preferred approach is to run ``alembic upgrade head`` before starting the
# server.  init_db() is retained so that the FastAPI ``@app.on_event("startup")``
# handler in server.py continues to work without modification.
#
# In production, this function is a no-op because Alembic has already created
# the tables.  In a fresh development environment without Alembic, it creates
# the tables from the model metadata as a convenience.

def init_db() -> None:
    """
    Ensure database tables exist.

    SQLite (development):
        ``create_all`` runs as a convenience for developers who have not yet
        run Alembic.  It is idempotent — existing tables are never dropped.

    PostgreSQL / Supabase (production):
        ``create_all`` is intentionally **skipped**.  Alembic owns the schema;
        running ``create_all`` on Postgres would create tables without
        initialising the ``alembic_version`` table, making future
        ``alembic upgrade head`` runs ambiguous or broken.
        Run ``alembic upgrade head`` to apply migrations.
    """
    import logging
    from sqlalchemy.exc import OperationalError

    _logger = logging.getLogger("venruk.db")

    _ensure_engine()

    # F-ALEMBIC-GUARD: only create schema automatically for SQLite.
    # PostgreSQL schema is owned exclusively by Alembic migrations.
    dialect = getattr(getattr(_engine, "dialect", None), "name", "")
    if dialect != "sqlite":
        _logger.warning(
            "venruk.db: PostgreSQL detected; schema must be managed via Alembic. "
            "Run 'alembic upgrade head' to apply pending migrations. "
            "Skipping Base.metadata.create_all()."
        )
        return

    _logger.info("venruk.db: Initializing local SQLite schema.")

    try:
        # create_all is idempotent: it skips tables that already exist.
        # Existing columns are never modified — that is Alembic's job.
        Base.metadata.create_all(bind=_engine)
    except OperationalError as exc:
        _logger.error(
            "venruk.db: failed to initialise database. "
            "Run 'alembic upgrade head' to apply pending migrations. "
            "If using Supabase, ensure IPv4 Direct mode is enabled or use "
            "the Transaction Pooler connection string (port 6543). "
            "Error: %s",
            exc,
        )
