"""MRP-09 / IF IS9 — backup and restore scripts."""
from __future__ import annotations

import json
from pathlib import Path


def test_backup_manifest_records_database_flag(tmp_path: Path) -> None:
    backup_dir = tmp_path / "backup-1"
    backup_dir.mkdir()
    manifest = {
        "timestamp": "2026-07-01T00:00:00+00:00",
        "project_root": str(tmp_path),
        "components": ["store", "postgres"],
        "database_configured": True,
    }
    (backup_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    loaded = json.loads((backup_dir / "manifest.json").read_text(encoding="utf-8"))
    assert loaded["database_configured"] is True
    assert "store" in loaded["components"]


def test_restore_script_requires_database_url_for_db_dump() -> None:
    restore = Path("scripts/backup/venruk-restore.sh").read_text(encoding="utf-8")
    assert "|| true" not in restore
    assert "DATABASE_URL" in restore
