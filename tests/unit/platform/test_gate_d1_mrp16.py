"""MRP-16 / GATE-D1 formal PASS."""
from __future__ import annotations

from pathlib import Path

from venruk.platform.gate_d1 import verify_gate_d1, write_gate_d1_pass_evidence
from venruk.platform.pqp_clearance import GATE_D1_MIN_SCORE


def test_gate_d1_pass() -> None:
    result = verify_gate_d1(repo_root=Path("."))
    assert result.passed, result.detail
    assert result.weighted_score >= GATE_D1_MIN_SCORE
    assert result.clearances_pass is True
    assert result.findings_pass is True


def test_write_gate_d1_pass_evidence() -> None:
    path = write_gate_d1_pass_evidence(repo_root=Path("."))
    assert path.exists()
    assert path.name == "gate-d1-pass-mrp16.json"
