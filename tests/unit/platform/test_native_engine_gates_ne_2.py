"""NE-2 — native engine gates (NE-G8…NE-G12)."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_gates import (
    all_gates_pass,
    gates_report_dict,
    verify_ne2_gates,
    verify_native_engine_gates,
)


def test_ne2_gates_pass() -> None:
    results = verify_ne2_gates(repo_root=Path("."))
    assert len(results) == 5
    assert all(r.passed for r in results)


def test_cumulative_gates_include_ne2() -> None:
    results = verify_native_engine_gates(repo_root=Path("."))
    assert len(results) >= 12
    assert all(r.gate_id for r in results)


def test_gates_report_sprint_ne2() -> None:
    report = gates_report_dict(repo_root=Path("."))
    assert report["sprint"] in {"NE-2", "NE-3", "NE-4", "NE-5", "NE-6", "NE-7", "NE-8"}
    assert report["total"] >= 12
