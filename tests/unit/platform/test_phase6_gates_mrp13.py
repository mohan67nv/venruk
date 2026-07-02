"""MRP-13 / P10-S4 — Phase 6 architecture gate verification."""
from __future__ import annotations

from pathlib import Path

from venruk.platform.phase6_gates import all_gates_pass, gates_report_dict, verify_phase6_gates


def test_all_seven_phase6_gates_pass() -> None:
    root = Path(".")
    results = verify_phase6_gates(repo_root=root)
    assert len(results) == 7
    assert all_gates_pass(results), [r for r in results if not r.passed]


def test_gates_report_schema() -> None:
    report = gates_report_dict(repo_root=Path("."))
    assert report["total"] == 7
    assert report["all_pass"] is True
    assert report["schema"] == "phase6-gates/1.0"
