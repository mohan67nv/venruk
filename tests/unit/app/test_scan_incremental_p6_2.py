"""P6-2 — ScanService incremental entry point."""
from __future__ import annotations

from pathlib import Path

from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode


def test_scan_incremental_uses_changed_mode(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("eval('1')\n", encoding="utf-8")
    result = ScanService(root_path=root).scan_incremental(persist=False)
    assert result.scan_mode == ScanMode.CHANGED
