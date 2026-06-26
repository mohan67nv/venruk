"""P6-2 — hot findings sidecar index."""
from __future__ import annotations

from pathlib import Path

from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.store._filesystem_indexes import FilesystemFindingIndex
from venruk.store._hot_findings import read_hot_findings_index


def test_hot_findings_sidecar_written_on_persist(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("password = 'hardcoded-secret'\n", encoding="utf-8")
    (root / "pyproject.toml").write_text('[project]\nname="repo"\nversion="0.1.0"\n', encoding="utf-8")

    result = ScanService(root_path=root).scan(scan_mode=ScanMode.QUICK, persist=True)
    sidecar = read_hot_findings_index(root, result.scan_id, limit=10)
    assert sidecar, "hot findings sidecar must be written on persist"

    index = FilesystemFindingIndex(root)
    hot = index.list_hot_findings(result.scan_id, limit=10)
    assert hot
    assert hot[0].severity in {"critical", "high", "medium", "low", "info"}
