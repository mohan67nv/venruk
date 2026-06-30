"""FND1 — SLO definitions as code (green path)."""
from __future__ import annotations

from venruk.platform.slo import (
    VENRUK_SLOS,
    error_budget_seconds,
    slo_by_name,
    validate_slos,
)


def test_at_least_twelve_slos_defined() -> None:
    assert len(VENRUK_SLOS) >= 12


def test_validate_slos_returns_no_errors() -> None:
    assert validate_slos() == []


def test_slo_names_are_unique_and_lookupable() -> None:
    for slo in VENRUK_SLOS:
        assert slo_by_name(slo.name) is slo
        assert slo.target_ms is not None or slo.target_pct is not None
        assert slo.window_days > 0
        assert slo.metric.startswith("venruk.")


def test_error_budget_formula() -> None:
    slo = slo_by_name("workspace_view_cached")
    assert slo is not None
    assert error_budget_seconds(slo) == 7 * 86400 * 0.005


def test_zero_tolerance_slos_have_no_budget() -> None:
    integrity = slo_by_name("snapshot_integrity")
    recall = slo_by_name("scanner_recall")
    assert integrity is not None and recall is not None
    assert integrity.error_budget_pct == 0.0
    assert recall.error_budget_pct == 0.0
    assert error_budget_seconds(integrity) == 0.0
