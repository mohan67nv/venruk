"""NE-3 — delta auth surface and CC-DELTA gate logic."""

from __future__ import annotations

from pathlib import Path

from venruk.scanners.delta.api_surface import compare_api_surface, delta_rule_ids

DELTA = Path("tests/benchmark/scanner/delta_samples")


def test_delta_rule_ids_count() -> None:
    assert len(delta_rule_ids()) == 4


def test_new_open_route_triggers_delta_auth_violations() -> None:
    before = (DELTA / "routes_before.py").read_text(encoding="utf-8")
    after = (DELTA / "routes_after_open.py").read_text(encoding="utf-8")
    violations = compare_api_surface(before, after, "routes_after_open.py")
    rule_ids = {v.rule_id for v in violations}
    assert "CC-DELTA-001" in rule_ids
    assert "CC-DELTA-002" in rule_ids


def test_unchanged_surface_has_no_delta_violations() -> None:
    before = (DELTA / "routes_before.py").read_text(encoding="utf-8")
    violations = compare_api_surface(before, before, "routes_before.py")
    assert not violations
