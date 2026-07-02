"""GATE-D1 formal PASS verification — MRP-16."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.platform.finding_ledger import verify_finding_ledger
from venruk.platform.master_scorecard import compute_master_scorecard
from venruk.platform.pqp_clearance import (
    GATE_D1_MIN_SCORE,
    all_mrp15_clearances_pass,
    all_pqp1_5_clearances_pass,
    verify_mrp15_clearances,
    verify_pqp1_5_clearances,
)


@dataclass(frozen=True)
class GateD1Result:
    passed: bool
    weighted_score: float
    clearances_pass: bool
    findings_pass: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "weighted_score": self.weighted_score,
            "clearances_pass": self.clearances_pass,
            "findings_pass": self.findings_pass,
            "detail": self.detail,
        }


def verify_gate_d1(*, repo_root: Path | None = None) -> GateD1Result:
    root = repo_root or Path(".")
    scorecard = compute_master_scorecard(repo_root=root)
    weighted = float(scorecard["weighted_score"])
    clearances = all_pqp1_5_clearances_pass(
        verify_pqp1_5_clearances(repo_root=root)
    ) and all_mrp15_clearances_pass(verify_mrp15_clearances(repo_root=root))
    findings = verify_finding_ledger(repo_root=root).passed
    score_ok = weighted >= GATE_D1_MIN_SCORE
    passed = score_ok and clearances and findings
    detail = "GATE-D1 PASS" if passed else "GATE-D1 blocked"
    return GateD1Result(passed, weighted, clearances, findings, detail)


def gate_d1_bundle(*, repo_root: Path | None = None) -> dict[str, Any]:
    result = verify_gate_d1(repo_root=repo_root)
    return {
        "schema": "gate-d1/1.0",
        "sprint": "MRP-16",
        "gate_d1_min": GATE_D1_MIN_SCORE,
        "findings_target": "181/181 closed + 1 superseded",
        **result.to_dict(),
    }


def write_gate_d1_pass_evidence(*, repo_root: Path | None = None) -> Path:
    root = repo_root or Path(".")
    out = root / "docs/platform_qualification/evidence/gate-d1-pass-mrp16.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(gate_d1_bundle(repo_root=root), indent=2), encoding="utf-8")
    return out
