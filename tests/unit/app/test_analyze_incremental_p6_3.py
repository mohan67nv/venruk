"""P6-3 — intelligence analyze incremental without re-scan."""
from __future__ import annotations

import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator


def test_analyze_incremental_skips_scan_step(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    run_result = MagicMock(scan_id="scan-existing", errors=[], ok=True)

    with patch.object(
        IntelligenceRuntimeOrchestrator,
        "run",
        return_value=run_result,
    ) as run_mock:
        orchestrator = IntelligenceRuntimeOrchestrator(repo)
        result = orchestrator.analyze_incremental(scan_id="scan-existing")

    run_mock.assert_called_once_with(scan=False, scan_id="scan-existing", persist=False)
    assert result.scan_id == "scan-existing"


def test_analyze_incremental_under_one_minute_budget(tmp_path: Path) -> None:
    """Re-analyze path should complete quickly when store data is present (mocked)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    run_result = MagicMock(scan_id="scan-fast", errors=[], ok=True)

    t0 = time.monotonic()
    with patch.object(
        IntelligenceRuntimeOrchestrator,
        "run",
        return_value=run_result,
    ):
        result = IntelligenceRuntimeOrchestrator(repo).analyze_incremental()
    elapsed = time.monotonic() - t0

    assert result.ok
    assert elapsed < 60
