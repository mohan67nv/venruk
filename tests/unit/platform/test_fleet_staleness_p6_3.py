"""P6-3 — fleet staleness monitor at 500+ repo scale."""
from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.platform.fleet_staleness import FleetStalenessMonitor
from venruk.platform.stale_data import StaleDataPolicy
from venruk.store._models import ScanManifest


def _manifest(scan_id: str, *, age_seconds: int) -> ScanManifest:
    ts = datetime.now(UTC) - timedelta(seconds=age_seconds)
    return ScanManifest(
        scan_id=scan_id,
        timestamp=ts,
        project_name="demo",
        findings_count=0,
    )


def test_fleet_staleness_evaluates_500_repos(tmp_path: Path) -> None:
    repos = []
    for i in range(500):
        repo = tmp_path / f"repo-{i:04d}"
        repo.mkdir()
        repos.append(str(repo))

    def fake_list_scans() -> list[ScanManifest]:
        idx = int(Path(fake_list_scans.repo_root).name.split("-")[-1])  # type: ignore[attr-defined]
        if idx % 3 == 0:
            return [_manifest(f"scan-{idx}", age_seconds=30)]
        if idx % 3 == 1:
            return [_manifest(f"scan-{idx}", age_seconds=7200)]
        return []

    policy = StaleDataPolicy(warn_after_seconds=3600, error_after_seconds=86_400)
    monitor = FleetStalenessMonitor(policy=policy)

    t0 = time.monotonic()
    with patch("venruk.platform.fleet_staleness.StoreFactory.resolve") as resolve:
        def _resolve(root: Path) -> MagicMock:
            store = MagicMock()
            store.list_scans = fake_list_scans
            fake_list_scans.repo_root = str(root)
            return store

        resolve.side_effect = _resolve
        report = monitor.evaluate(tuple(repos))
    elapsed = time.monotonic() - t0

    assert report.repo_count == 500
    assert report.fresh + report.warn + report.stale + report.missing == 500
    assert report.fresh > 0
    assert report.warn > 0
    assert report.missing > 0
    assert elapsed < 5, f"500-repo staleness evaluation took {elapsed:.1f}s"
