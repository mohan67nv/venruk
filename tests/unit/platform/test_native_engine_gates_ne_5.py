"""NE-5 — native engine gates (NE-G23…NE-G27)."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_gates import (
    all_gates_pass,
    gates_report_dict,
    verify_ne5_gates,
    verify_native_engine_gates,
)


def test_ne5_gates_pass() -> None:
    results = verify_ne5_gates(repo_root=Path("."))
    assert len(results) == 5
    assert all(r.passed for r in results)


def test_cumulative_gates_include_ne5() -> None:
    results = verify_native_engine_gates(repo_root=Path("."))
    assert len(results) >= 27
    assert all_gates_pass(results)


def test_gates_report_sprint_ne5() -> None:
    report = gates_report_dict(repo_root=Path("."))
    assert report["sprint"] in {"NE-5", "NE-6", "NE-7", "NE-8"}
    assert report["total"] >= 27
