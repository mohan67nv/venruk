"""MRP-16 / GATE-D2 Phase 6 GO."""
from __future__ import annotations

from pathlib import Path

from venruk.platform.gate_d2 import verify_gate_d2, write_gate_d2_pass_evidence


def test_gate_d2_phase6_go() -> None:
    result = verify_gate_d2(repo_root=Path("."))
    assert result.passed, result.detail
    assert result.gate_d1_pass is True
    assert result.phase6_gates_pass is True
    assert result.workspace_service_live is True
    assert result.observability_deployed is True
    assert result.authorization_doc is True


def test_write_gate_d2_pass_evidence() -> None:
    path = write_gate_d2_pass_evidence(repo_root=Path("."))
    assert path.exists()
    assert path.name == "gate-d2-pass-mrp16.json"
