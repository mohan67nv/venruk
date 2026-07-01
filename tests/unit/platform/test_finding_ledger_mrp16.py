"""MRP-16 / finding ledger 182/182 verification."""
from __future__ import annotations

from pathlib import Path

from venruk.platform.finding_ledger import (
    FINDING_CLOSED_TARGET,
    FINDING_TOTAL,
    verify_finding_ledger,
)


def test_finding_ledger_all_closed() -> None:
    result = verify_finding_ledger(repo_root=Path("."))
    assert result.passed, result.detail
    assert result.total_tracked == FINDING_TOTAL
    assert result.closed == FINDING_CLOSED_TARGET
    assert result.open_count == 0
