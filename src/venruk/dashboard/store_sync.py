"""Sync dashboard data from Intelligence Store (Phase 1.8 / 2C.1)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from venruk.dashboard.models.db import DBFinding, DBScan


def sync_store_to_db(project_root: Path, db: Session) -> dict[str, Any]:
    """
    Load latest scan from Intelligence Store into dashboard SQLite.

    Does not modify Gen1–Gen3 — reads via IntelligenceContextProvider only.
    """
    from venruk.intelligence.context import IntelligenceContextProvider
    from venruk.store import StoreFactory

    try:
        store = StoreFactory.resolve(project_root)
    except Exception as exc:
        return {"status": "error", "message": f"Store not initialized: {exc}"}

    load = IntelligenceContextProvider(store).load_latest()
    if not load.ok or load.context is None:
        return {"status": "error", "message": load.message or "No scans in store"}

    ctx = load.context
    result = ctx.scan_result
    db.query(DBFinding).delete()

    for f in result.findings:
        loc = f.location
        db_finding = DBFinding(
            id=f.id,
            scan_id=result.scan_id,
            finding_id=f.id,
            title=f.title,
            description=f.description,
            severity=f.severity.value if hasattr(f.severity, "value") else str(f.severity),
            category=f.category.value if hasattr(f.category, "value") else str(f.category),
            confidence=f.confidence.value if hasattr(f.confidence, "value") else str(f.confidence),
            file_path=loc.file_path if loc else "",
            start_line=loc.start_line if loc else 0,
            rule_id=f.rule_id,
            scanner=f.scanner,
        )
        db.merge(db_finding)

    db_scan = DBScan(
        id=result.scan_id,
        project_name=result.project_name or project_root.name,
        timestamp=result.timestamp,
        duration_seconds=result.duration_seconds,
        files_scanned=result.files_scanned,
        lines_scanned=result.lines_scanned,
    )
    db.merge(db_scan)
    db.commit()

    return {
        "status": "ok",
        "source": "IntelligenceStore",
        "scan_id": result.scan_id,
        "synced": len(result.findings),
    }
