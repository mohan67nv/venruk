"""MRP-07 / AR AS8 — Store index contract tests."""
from __future__ import annotations

from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.store._filesystem_indexes import FilesystemFindingIndex, FilesystemScanSnapshotIndex


def test_scan_snapshot_index_lists_recent(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("password='secret'\n")
    (root / "pyproject.toml").write_text('[project]\nname="repo"\nversion="0.1.0"\n')
    ScanService(root_path=root).scan(scan_mode=ScanMode.QUICK, persist=True)
    entries = FilesystemScanSnapshotIndex(root).list_recent(limit=5)
    assert entries
    assert entries[0].scan_id


def test_finding_index_search_by_rule(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("password='secret'\n")
    (root / "pyproject.toml").write_text('[project]\nname="repo"\nversion="0.1.0"\n')
    scan = ScanService(root_path=root).scan(scan_mode=ScanMode.QUICK, persist=True)
    index = FilesystemFindingIndex(root)
    by_scan = index.list_by_scan(scan.scan_id, limit=10)
    assert by_scan
    hits = index.search(by_scan[0].rule_id[:4], limit=5)
    assert hits
