"""MRP-14 / PQP 1–5 clearance verification."""
from __future__ import annotations

from pathlib import Path

from venruk.platform.pqp_clearance import (
    all_pqp1_5_clearances_pass,
    clearance_bundle,
    verify_pqp1_5_clearances,
)


def test_pqp1_5_all_clearances_pass() -> None:
    results = verify_pqp1_5_clearances(repo_root=Path("."))
    assert len(results) == 5
    assert all_pqp1_5_clearances_pass(results), [r for r in results if not r.passed]


def test_clearance_bundle_all_pass() -> None:
    bundle = clearance_bundle(repo_root=Path("."))
    assert bundle["total"] == 5
    assert bundle["all_pass"] is True
