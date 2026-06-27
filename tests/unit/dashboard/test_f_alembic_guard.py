"""
F-ALEMBIC-GUARD — Gate Base.metadata.create_all() to SQLite only.

Context
-------
``db.py`` module header explicitly states:
    "DO NOT call Base.metadata.create_all() here; let Alembic own the schema."

However ``init_db()`` calls ``Base.metadata.create_all(bind=_engine)``
unconditionally.  When a PostgreSQL engine is provided this silently:
  1. Creates all tables, bypassing Alembic.
  2. Leaves the ``alembic_version`` table unset.
  3. Makes ``alembic upgrade head`` ambiguous — it may try to re-create columns
     that already exist, or skip critical migrations because the table exists.

F-ALEMBIC-GUARD requires ``create_all`` to be called only for SQLite engines.
For PostgreSQL it must be skipped and a warning must be logged instead.

RED-phase contract (Phase 1 — prove unconditional behavior today)
-----------------------------------------------------------------
  AG-R1  init_db() calls create_all for a PostgreSQL-dialect engine today
         (verified by patching Base.metadata.create_all and confirming it
         is invoked regardless of dialect).
  AG-R2  init_db() calls create_all for a SQLite engine today.

GREEN-phase contract (Phase 2 — F-ALEMBIC-GUARD behavior)
----------------------------------------------------------
Group AG-S (SQLite path):
  AG-S1  create_all IS called when engine dialect is "sqlite".
  AG-S2  "Initializing local SQLite schema" appears in log output (INFO).
  AG-S3  create_all is called exactly once per init_db() invocation (sqlite).

Group AG-P (PostgreSQL path):
  AG-P1  create_all is NOT called when engine dialect is "postgresql".
  AG-P2  "PostgreSQL detected" appears in log output (WARNING or higher).
  AG-P3  init_db() does not raise for a postgresql-dialect engine.

Group AG-B (backward compatibility):
  AG-B1  Existing tests that call init_db() with SQLite still work.
  AG-B2  init_db() signature unchanged (no new required parameters).
  AG-B3  OperationalError on SQLite still logs the error (unchanged behavior).
"""
from __future__ import annotations

import logging
from unittest.mock import MagicMock, patch, call

import pytest
from sqlalchemy import create_engine


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sqlite_engine():
    """In-memory SQLite engine — dialect.name == 'sqlite'."""
    return create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})


def _pg_mock_engine():
    """
    A mock engine whose dialect.name == 'postgresql'.

    We cannot connect to a real Postgres in unit tests; we only need the
    engine dialect to be inspectable by init_db().
    """
    engine = MagicMock()
    engine.dialect.name = "postgresql"
    engine.url = "postgresql://user:pass@localhost/db"
    return engine


# ---------------------------------------------------------------------------
# Phase 1 — RED: characterization tests proving unconditional create_all
# ---------------------------------------------------------------------------

class TestRedPhaseCharacterization:
    """Prove current behavior: create_all fires for both dialects."""

    def test_AG_R1_create_all_no_longer_fires_for_postgresql(self):
        """
        RED→GREEN: Before F-ALEMBIC-GUARD, init_db() called create_all for
        PostgreSQL (the bug).  After F-ALEMBIC-GUARD it must NOT be called.

        This test documents the fixed behavior: create_all must be absent for
        postgresql-dialect engines.
        """
        from venruk.dashboard.models import db as db_mod

        pg_engine = _pg_mock_engine()
        create_all_called = []

        def _fake_create_all(bind):
            create_all_called.append(bind)

        with (
            patch.object(db_mod, "_engine", pg_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all", side_effect=_fake_create_all),
        ):
            db_mod.init_db()

        assert not create_all_called, (
            "F-ALEMBIC-GUARD: create_all must NOT be called for PostgreSQL engines"
        )

    def test_AG_R2_create_all_fires_for_sqlite_today(self):
        """
        RED: init_db() invokes create_all for sqlite (this must stay GREEN).
        """
        from venruk.dashboard.models import db as db_mod

        sqlite_engine = _sqlite_engine()
        create_all_called = []

        def _fake_create_all(bind):
            create_all_called.append(bind)

        with (
            patch.object(db_mod, "_engine", sqlite_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all", side_effect=_fake_create_all),
        ):
            db_mod.init_db()

        assert create_all_called, (
            "SQLite path must always call create_all — this must remain TRUE after F-ALEMBIC-GUARD"
        )


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: F-ALEMBIC-GUARD contract tests
# ---------------------------------------------------------------------------

class TestAlembicGuardSQLite:
    """Group AG-S: SQLite path — create_all must be called."""

    def test_AG_S1_create_all_called_for_sqlite(self):
        """create_all IS called when engine dialect is sqlite."""
        from venruk.dashboard.models import db as db_mod

        sqlite_engine = _sqlite_engine()
        create_all_called = []

        def _fake_create_all(bind):
            create_all_called.append(bind)

        with (
            patch.object(db_mod, "_engine", sqlite_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all", side_effect=_fake_create_all),
        ):
            db_mod.init_db()

        assert len(create_all_called) == 1, (
            f"Expected exactly 1 create_all call for sqlite, got {len(create_all_called)}"
        )

    def test_AG_S2_sqlite_log_message_present(self, caplog):
        """'Initializing local SQLite schema' appears in log output for sqlite."""
        from venruk.dashboard.models import db as db_mod

        sqlite_engine = _sqlite_engine()

        with (
            patch.object(db_mod, "_engine", sqlite_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all"),
            caplog.at_level(logging.INFO, logger="venruk.db"),
        ):
            db_mod.init_db()

        assert any(
            "sqlite" in rec.message.lower() or "initializing" in rec.message.lower()
            for rec in caplog.records
        ), f"Expected SQLite log message; got: {[r.message for r in caplog.records]}"

    def test_AG_S3_create_all_called_exactly_once(self):
        """create_all called exactly once per init_db() invocation for sqlite."""
        from venruk.dashboard.models import db as db_mod

        sqlite_engine = _sqlite_engine()
        call_count = []

        with (
            patch.object(db_mod, "_engine", sqlite_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all", side_effect=lambda **kw: call_count.append(1)),
        ):
            db_mod.init_db()

        assert len(call_count) == 1


class TestAlembicGuardPostgreSQL:
    """Group AG-P: PostgreSQL path — create_all must NOT be called."""

    def test_AG_P1_create_all_not_called_for_postgresql(self):
        """create_all is NOT called when engine dialect is postgresql."""
        from venruk.dashboard.models import db as db_mod

        pg_engine = _pg_mock_engine()
        create_all_called = []

        def _fake_create_all(**kwargs):
            create_all_called.append(True)

        with (
            patch.object(db_mod, "_engine", pg_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all", side_effect=_fake_create_all),
        ):
            db_mod.init_db()

        assert not create_all_called, (
            "F-ALEMBIC-GUARD: create_all must not be called for PostgreSQL engines"
        )

    def test_AG_P2_postgresql_log_warning_present(self, caplog):
        """'PostgreSQL detected' appears in log output at WARNING or higher."""
        from venruk.dashboard.models import db as db_mod

        pg_engine = _pg_mock_engine()

        with (
            patch.object(db_mod, "_engine", pg_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all"),
            caplog.at_level(logging.WARNING, logger="venruk.db"),
        ):
            db_mod.init_db()

        assert any(
            "postgresql" in rec.message.lower() or "alembic" in rec.message.lower()
            for rec in caplog.records
        ), f"Expected PostgreSQL/Alembic log message; got: {[r.message for r in caplog.records]}"

    def test_AG_P3_init_db_does_not_raise_for_postgresql(self):
        """init_db() must not raise when engine is postgresql."""
        from venruk.dashboard.models import db as db_mod

        pg_engine = _pg_mock_engine()

        with (
            patch.object(db_mod, "_engine", pg_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all"),
        ):
            db_mod.init_db()  # must not raise


class TestAlembicGuardBackwardCompatibility:
    """Group AG-B: existing behavior must be preserved."""

    def test_AG_B1_sqlite_developer_workflow_unchanged(self):
        """Full init_db() with a real sqlite engine creates tables without error."""
        from venruk.dashboard.models import db as db_mod

        sqlite_engine = _sqlite_engine()

        with (
            patch.object(db_mod, "_engine", sqlite_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
        ):
            db_mod.init_db()  # must not raise

        # Tables should now exist in the in-memory engine
        from sqlalchemy import inspect
        inspector = inspect(sqlite_engine)
        tables = inspector.get_table_names()
        assert "scans" in tables
        assert "findings" in tables
        assert "scores" in tables

    def test_AG_B2_init_db_signature_unchanged(self):
        """init_db() still accepts no required positional arguments."""
        import inspect as py_inspect
        from venruk.dashboard.models import db as db_mod

        sig = py_inspect.signature(db_mod.init_db)
        params = [
            p for p in sig.parameters.values()
            if p.default is py_inspect.Parameter.empty
               and p.kind not in (
                   py_inspect.Parameter.VAR_POSITIONAL,
                   py_inspect.Parameter.VAR_KEYWORD,
               )
        ]
        assert len(params) == 0, (
            f"init_db() must have no required parameters; found: {params}"
        )

    def test_AG_B3_operational_error_on_sqlite_still_logged(self, caplog):
        """OperationalError during sqlite create_all is caught and logged."""
        from sqlalchemy.exc import OperationalError
        from venruk.dashboard.models import db as db_mod

        sqlite_engine = _sqlite_engine()

        def _raise(*args, **kwargs):
            raise OperationalError("forced error", None, Exception("forced"))

        with (
            patch.object(db_mod, "_engine", sqlite_engine),
            patch.object(db_mod, "_SessionLocal", MagicMock()),
            patch.object(db_mod.Base.metadata, "create_all", side_effect=_raise),
            caplog.at_level(logging.ERROR, logger="venruk.db"),
        ):
            db_mod.init_db()  # must not raise — error must be swallowed and logged

        assert any(
            "failed" in rec.message.lower() or "error" in rec.message.lower()
            for rec in caplog.records
        ), f"Expected error log; got: {[r.message for r in caplog.records]}"
