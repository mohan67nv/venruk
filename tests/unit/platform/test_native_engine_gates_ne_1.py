"""NE-1 — native engine architecture gates."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_gates import (
    all_gates_pass,
    gates_report_dict,
    verify_ne1_gates,
    verify_native_engine_gates,
)


def test_all_seven_ne1_gates_pass() -> None:
    root = Path(".")
    results = verify_ne1_gates(repo_root=root)
    assert len(results) == 7
    assert all(r.passed for r in results)


def test_gates_report_schema() -> None:
    report = gates_report_dict(repo_root=Path("."))
    assert report["schema"] == "native-engine-gates/1.0"
    assert report["sprint"] in {"NE-1", "NE-2", "NE-3", "NE-4", "NE-5", "NE-6", "NE-7", "NE-8"}
    assert report["total"] >= 7
