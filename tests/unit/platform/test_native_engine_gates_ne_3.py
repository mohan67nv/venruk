"""NE-3 — native engine gates (NE-G13…NE-G17)."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_gates import (
    all_gates_pass,
    gates_report_dict,
    verify_ne3_gates,
    verify_native_engine_gates,
)


def test_ne3_gates_pass() -> None:
    results = verify_ne3_gates(repo_root=Path("."))
    assert len(results) == 5
    assert all(r.passed for r in results)


def test_cumulative_gates_include_ne3() -> None:
    results = verify_native_engine_gates(repo_root=Path("."))
    assert len(results) >= 17


def test_gates_report_sprint_ne3() -> None:
    report = gates_report_dict(repo_root=Path("."))
    assert report["sprint"] in {"NE-3", "NE-4", "NE-5", "NE-6", "NE-7", "NE-8"}
    assert report["total"] >= 17
