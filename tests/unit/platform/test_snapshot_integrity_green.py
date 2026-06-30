"""FND1 — snapshot content_hash integrity verification."""
from __future__ import annotations

from venruk.contracts.snapshot import IntelligenceSnapshot, SnapshotStore
from venruk.platform.snapshot_integrity import (
    expected_content_hash,
    run_snapshot_integrity_check,
    verify_snapshot_content_hash,
)
from venruk.workspace import create_workspace


def test_expected_content_hash_matches_workspace_payload(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    snapshot = IntelligenceSnapshot.from_workspace(ws)
    assert verify_snapshot_content_hash(snapshot)
    assert snapshot.content_hash == expected_content_hash(snapshot)


def test_integrity_job_detects_tampered_snapshot(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    snapshot = IntelligenceSnapshot.from_workspace(ws)
    tampered = IntelligenceSnapshot.from_dict({**snapshot.to_dict(), "content_hash": "bad-hash"})
    SnapshotStore(root).save(tampered)

    report = run_snapshot_integrity_check(root, limit=5)
    assert report.checked == 1
    assert report.passed == 0
    assert not report.ok


def test_integrity_job_passes_valid_snapshot(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("y = 2\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    SnapshotStore(root).save(IntelligenceSnapshot.from_workspace(ws))

    report = run_snapshot_integrity_check(root, limit=5)
    assert report.checked == 1
    assert report.passed == 1
    assert report.ok
