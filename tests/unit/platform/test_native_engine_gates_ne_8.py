"""NE-8 — native engine launch gates (NE-G40…NE-G46)."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_gates import (
    all_gates_pass,
    gates_report_dict,
    verify_ne8_gates,
    verify_native_engine_gates,
)


def test_ne8_gates_pass() -> None:
    results = verify_ne8_gates(repo_root=Path("."))
    assert len(results) == 7
    assert all(r.passed for r in results)


def test_cumulative_gates_include_ne8() -> None:
    results = verify_native_engine_gates(repo_root=Path("."))
    assert len(results) == 46
    assert all_gates_pass(results)


def test_gates_report_sprint_ne8() -> None:
    report = gates_report_dict(repo_root=Path("."))
    assert report["sprint"] == "NE-8"
    assert report["total"] == 46
