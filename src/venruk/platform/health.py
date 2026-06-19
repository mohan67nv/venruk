"""Health probes for API and dashboard servers (MRP-06 / IF IS6)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def liveness_payload(*, service: str) -> dict[str, str]:
    """Process is up — no dependency checks."""
    return {"status": "ok", "service": service, "probe": "live"}


def _database_url() -> str | None:
    return os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")


def check_database_ready() -> tuple[bool, dict[str, Any]]:
    """Ping SQLAlchemy engine when a database URL is configured."""
    url = _database_url()
    if not url:
        return True, {"database": "not_configured"}

    try:
        from sqlalchemy import create_engine, text

        engine = create_engine(url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return True, {"database": "ok"}
    except Exception as exc:
        return False, {"database": "unavailable", "error": str(exc)[:200]}


def check_store_ready(project_root: Path | None = None) -> tuple[bool, dict[str, Any]]:
    """Verify intelligence store is reachable on the configured backend."""
    root = project_root or Path(os.environ.get("VENRUK_PROJECT_ROOT", os.getcwd()))
    try:
        from venruk.store import StoreFactory

        store = StoreFactory.resolve(root)
        if hasattr(store, "has_scan"):
            store.has_scan("__health_probe__")
        elif hasattr(store, "list_scans"):
            store.list_scans(limit=1)
        return True, {"store": "ok", "backend": type(store).__name__}
    except Exception as exc:
        return False, {"store": "unavailable", "error": str(exc)[:200]}


def readiness_payload(
    *,
    service: str,
    project_root: Path | None = None,
    require_database: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Deep readiness: DB (when configured/required) + store."""
    checks: dict[str, Any] = {"service": service, "probe": "ready"}
    ok = True

    db_ok, db_info = check_database_ready()
    checks.update(db_info)
    if require_database or _database_url():
        ok = ok and db_ok

    store_ok, store_info = check_store_ready(project_root)
    checks.update(store_info)
    ok = ok and store_ok

    checks["status"] = "ok" if ok else "degraded"
    status_code = 200 if ok else 503
    return status_code, checks
