"""MRP-15 / PQP 6–10 clearance verification."""
from __future__ import annotations

from pathlib import Path

from venruk.platform.pqp_clearance import (
    all_mrp15_clearances_pass,
    mrp15_clearance_bundle,
    verify_mrp15_clearances,
)


def test_mrp15_all_clearances_pass() -> None:
    results = verify_mrp15_clearances(repo_root=Path("."))
    assert len(results) == 8
    assert all_mrp15_clearances_pass(results), [r for r in results if not r.passed]


def test_mrp15_clearance_bundle_all_pass() -> None:
    bundle = mrp15_clearance_bundle(repo_root=Path("."))
    assert bundle["total"] == 8
    assert bundle["all_pass"] is True
