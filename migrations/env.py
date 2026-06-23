"""
Alembic migration environment.

This file is loaded by every ``alembic`` command.  It:

1.  Reads the database URL from the environment (SUPABASE_DB_URL preferred,
    local SQLite fallback for development).
2.  Imports the SQLAlchemy ``Base`` from the application models so that
    ``--autogenerate`` can diff the live schema against the declared models.
3.  Runs migrations in *offline* mode (emit raw SQL) or *online* mode
    (connect and apply).

Offline mode is useful for auditing SQL before applying it to production:
    uv run alembic upgrade head --sql > migration.sql

Online mode is the default:
    uv run alembic upgrade head
"""

from __future__ import annotations

import os
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

# ── Application model import ───────────────────────────────────────────────────
# Import the declarative Base so Alembic can introspect all mapped tables.
# This must happen before context.configure() so that target_metadata is set.
from codecto.dashboard.models.db import Base  # noqa: E402

# ── Alembic Config object ─────────────────────────────────────────────────────
# Provides access to values in alembic.ini.
config = context.config

# ── Logging ────────────────────────────────────────────────────────────────────
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ── Database URL resolution ────────────────────────────────────────────────────
# Priority:
#   1. SUPABASE_DB_URL   — production Supabase Postgres
#   2. DATABASE_URL      — generic override (CI, staging)
#   3. Local SQLite      — development fallback (zero config)
#
# Supabase connection notes:
#   • Use the *Transaction Pooler* URL (port 6543) for serverless / short-lived
#     connections.  The Direct connection (port 5432) is better for long-running
#     services but requires IPv4 Direct mode to be enabled in Supabase settings.
#   • Format: postgresql://postgres.[project-id]:[password]@
#               aws-0-[region].pooler.supabase.com:6543/postgres
#   • Set pool_pre_ping=True (done below) to survive Supabase's idle-connection
#     recycling.

_LOCAL_SQLITE = f"sqlite:///{Path.home() / '.codecto' / 'enterprise.db'}"

def _get_database_url() -> str:
    url = (
        os.environ.get("SUPABASE_DB_URL")
        or os.environ.get("DATABASE_URL")
        or _LOCAL_SQLITE
    )
    return url


# ── Target metadata ───────────────────────────────────────────────────────────
# All tables declared on Base will be compared against the live schema when
# running ``alembic revision --autogenerate``.
target_metadata = Base.metadata


# ── Engine configuration helpers ──────────────────────────────────────────────

def _get_engine_options(url: str) -> dict:
    """
    Return SQLAlchemy engine keyword arguments appropriate for the target DB.

    SQLite requires ``check_same_thread=False`` (used by FastAPI's thread pool).
    Postgres should use NullPool for Alembic (one-shot migration connections)
    or QueuePool with pool_pre_ping for the application engine.
    """
    if "sqlite" in url:
        return {
            "connect_args": {"check_same_thread": False},
            "poolclass": pool.StaticPool,
        }
    return {
        # Keep-alive for Supabase idle-connection recycling.
        "pool_pre_ping": True,
        # Use NullPool during migrations — each migration step gets its own
        # connection and we don't want idle connections held between steps.
        "poolclass": pool.NullPool,
    }


# ── Offline mode ──────────────────────────────────────────────────────────────

def run_migrations_offline() -> None:
    """
    Emit migration SQL to stdout without connecting to the database.

    Useful for:
      • Auditing SQL before applying to production.
      • Generating SQL for DBAs who manage the Supabase schema manually.
      • CI pipelines that validate migration correctness without a live DB.

    Usage:
        uv run alembic upgrade head --sql
        uv run alembic upgrade head --sql | psql $SUPABASE_DB_URL
    """
    url = _get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # Render ``CREATE TABLE`` only for tables that don't exist yet.
        render_as_batch=("sqlite" in url),
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


# ── Online mode ───────────────────────────────────────────────────────────────

def run_migrations_online() -> None:
    """
    Connect to the database and apply migrations directly.

    This is the default mode when running ``alembic upgrade head``.
    """
    url = _get_database_url()

    # For SQLite, ensure the parent directory exists before connecting.
    if "sqlite" in url:
        db_path = Path(url.replace("sqlite:///", ""))
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Inject the resolved URL into the Alembic config so engine_from_config
    # picks it up.  This keeps the URL out of alembic.ini (no secrets in git).
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = url

    engine_kwargs = _get_engine_options(url)
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        **engine_kwargs,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # SQLite requires batch mode for ALTER TABLE operations.
            render_as_batch=("sqlite" in url),
            # Detect column type changes (e.g., String → Text).
            compare_type=True,
            # Detect server-default changes.
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


# ── Entrypoint ────────────────────────────────────────────────────────────────

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
