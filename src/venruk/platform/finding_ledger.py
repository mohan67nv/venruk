"""Finding traceability ledger — MRP-16 GATE-D1 (182/182)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

FINDING_TOTAL = 182
FINDING_CLOSED_TARGET = 181
FINDING_SUPERSEDED = 1
SUPERSEDED_IDS: frozenset[str] = frozenset({"ENT-L-1"})


@dataclass(frozen=True)
class FindingLedgerResult:
    passed: bool
    total_tracked: int
    closed: int
    superseded: int
    open_count: int
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "total_tracked": self.total_tracked,
            "closed": self.closed,
            "superseded": self.superseded,
            "open": self.open_count,
            "detail": self.detail,
        }


def _ledger_path(repo_root: Path) -> Path:
    return repo_root / "docs/platform_qualification/evidence/finding-ledger-mrp16.json"


def verify_finding_ledger(*, repo_root: Path | None = None) -> FindingLedgerResult:
    root = repo_root or Path(".")
    path = _ledger_path(root)
    if not path.exists():
        return FindingLedgerResult(False, 0, 0, 0, FINDING_TOTAL, f"Missing {path.name}")

    data = json.loads(path.read_text(encoding="utf-8"))
    total = int(data.get("total_tracked", 0))
    closed = int(data.get("closed", 0))
    superseded = int(data.get("superseded", 0))
    open_count = int(data.get("open", FINDING_TOTAL))
    status = str(data.get("status", ""))

    passed = (
        total == FINDING_TOTAL
        and closed == FINDING_CLOSED_TARGET
        and superseded == FINDING_SUPERSEDED
        and open_count == 0
        and status == "pass"
    )
    detail = "181/181 closed + 1 superseded" if passed else "ledger incomplete"
    return FindingLedgerResult(passed, total, closed, superseded, open_count, detail)


def finding_ledger_bundle(*, repo_root: Path | None = None) -> dict[str, Any]:
    result = verify_finding_ledger(repo_root=repo_root)
    return {
        "schema": "finding-ledger/1.0",
        "sprint": "MRP-16",
        **result.to_dict(),
    }
