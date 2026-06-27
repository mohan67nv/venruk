"""
GA-3A Observability Persistence — ``limits_hit``, ``finding_diagnostics``,
``analysis_complete``.

Context
-------
GA-3A introduced runtime guardrails on ``ReachabilityAnalyzer``:

  - ``max_total_attack_paths``   (default 10 000)
  - ``max_paths_per_finding``    (default 20)
  - ``max_entrypoints_bfs``      (default 200)

When a guardrail fires, the analyser sets:

  ``ReachabilityReport.limits_hit``           — dict of triggered flags
  ``ReachabilityReport.finding_diagnostics``  — per-finding audit record

These fields exist on the in-memory report after RC1 hardening but are NOT
written into ``attack_paths.v1`` by ``_build_attack_path_block()``.

Consequence: persisted ``finding_meta`` may carry UNREACHABLE/HIGH verdicts
that are artefacts of path-budget exhaustion; downstream consumers (SARIF,
dashboard, CLI on re-loaded scans) cannot detect this.

Design review (docs/RISK4_GA3A_OBSERVABILITY_VERIFICATION.md) approved the
following additive extension to ``attack_paths.v1``:

  ``limits_hit``          — verbatim from ``report.limits_hit`` (plain dict)
  ``finding_diagnostics`` — {finding_id: FindingDiagnostics.to_dict()}
  ``analysis_complete``   — derived bool: ``not bool(report.limits_hit)``

Schema version remains ``"attack_paths.v1"`` (additive, GA-1.1 precedent).

Phase 1 — RED (prove fields absent today)
-----------------------------------------
  OB-R1  ``limits_hit`` not in ``_build_attack_path_block()`` output.
  OB-R2  ``finding_diagnostics`` not in block output.
  OB-R3  ``analysis_complete`` not in block output.
  OB-R4  ``AttackPathsBlock`` has no ``limits_hit`` attribute.
  OB-R5  ``AttackPathsBlock`` has no ``finding_diagnostics`` attribute.
  OB-R6  ``AttackPathsBlock`` has no ``analysis_complete`` attribute.

Phase 2 — GREEN
---------------
Group OB-S (serialisation — _build_attack_path_block)
  OB-S1  ``limits_hit`` present in block output.
  OB-S2  ``finding_diagnostics`` present in block output.
  OB-S3  ``analysis_complete`` present in block output.
  OB-S4  ``analysis_complete`` is False when ``limits_hit`` populated.
  OB-S5  ``analysis_complete`` is True when ``limits_hit`` empty.
  OB-S6  Block output is JSON-serialisable with new fields.
  OB-S7  ``limits_hit`` reflects exact flags set by guardrails.
  OB-S8  ``finding_diagnostics`` contains one record per analyzed finding.
  OB-S9  ``finding_diagnostics`` values include ``depth_limit_hit``,
         ``hard_gaps_in_scope``, ``entrypoints_checked``.

Group OB-L (loader — load_attack_paths_block)
  OB-L1  Round-trip: ``limits_hit`` flags survive serialise/deserialise.
  OB-L2  Round-trip: ``finding_diagnostics.depth_limit_hit`` survives.
  OB-L3  Round-trip: ``finding_diagnostics.hard_gaps_in_scope`` survives.
  OB-L4  ``analysis_complete`` survives round-trip.
  OB-L5  ``FindingDiagnostics`` objects returned in ``finding_diagnostics``.

Group OB-C (compatibility — old blocks load safely)
  OB-C1  Old block (pre-fix, no new keys) loads; ``limits_hit`` defaults ``{}``.
  OB-C2  Old block loads; ``finding_diagnostics`` defaults ``{}``.
  OB-C3  Old block loads; ``analysis_complete`` defaults ``True``.
  OB-C4  ``schema_version`` unchanged — still ``"attack_paths.v1"``.
  OB-C5  GA-1 baseline block (no ``node_locations``) still loads correctly.

Group OB-I (integration — forced guardrail activation)
  OB-I1  After scan with ``max_total_attack_paths=1``:
         ``analysis_complete`` is False in persisted metadata.
  OB-I2  After scan with ``max_entrypoints_bfs=1``:
         ``limits_hit["max_entrypoints_bfs_hit"]`` is True.
  OB-I3  After normal scan (no limits hit):
         ``analysis_complete`` is True.

Group OB-N (non-regression)
  OB-N1  ``attack_paths`` list unchanged.
  OB-N2  ``finding_meta`` dict unchanged.
  OB-N3  ``node_locations`` dict unchanged.
  OB-N4  ``stats`` dict unchanged.
  OB-N5  ``schema_version`` unchanged.
  OB-N6  GA-1 S-2 through S-15 still pass (existing key set intact).
"""
from __future__ import annotations

import json
from dataclasses import fields as dc_fields
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from venruk.intelligence.reachability_models import (
    FindingDiagnostics,
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityStatus,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_SCHEMA_VERSION = "attack_paths.v1"

_BASELINE_LIMITS_HIT: dict[str, Any] = {
    "max_total_attack_paths_hit": True,
    "max_paths_per_finding_hit": False,
    "max_entrypoints_bfs_hit": True,
    "entrypoints_skipped": 42,
}

_FINDING_ID = "f-obs-001"


def _make_diag(finding_id: str = _FINDING_ID) -> FindingDiagnostics:
    return FindingDiagnostics(
        finding_id=finding_id,
        entrypoints_checked=10,
        nodes_visited=350,
        hard_gaps_in_scope=2,
        soft_gaps_in_scope=1,
        depth_limit_hit=True,
        ghost_entrypoints_skipped=3,
        target_callables_found=1,
        ambiguous_aliases_in_resolution=0,
    )


def _make_meta(finding_id: str = _FINDING_ID) -> ReachabilityMeta:
    return ReachabilityMeta(
        finding_id=finding_id,
        status=ReachabilityStatus.UNREACHABLE,
        confidence=ReachabilityConfidence.HIGH,
        entrypoint_ids=[],
        attack_path_ids=[],
    )


def _make_report(
    limits_hit: dict | None = None,
    diagnostics: dict | None = None,
    finding_id: str = _FINDING_ID,
):
    """Build a minimal mock ReachabilityReport."""
    report = MagicMock()
    report.limits_hit = limits_hit if limits_hit is not None else {}
    report.finding_diagnostics = diagnostics if diagnostics is not None else {
        finding_id: _make_diag(finding_id)
    }
    report.entrypoints = []
    report.finding_meta = {finding_id: _make_meta(finding_id)}
    report.stats = {
        "entrypoints": 0,
        "attack_paths": 0,
        "findings_analyzed": 1,
        "findings_reachable": 0,
        "findings_unreachable": 1,
        "findings_unknown": 0,
        "unresolved_calls": 0,
    }
    return report


def _build_block(
    limits_hit: dict | None = None,
    diagnostics: dict | None = None,
    finding_id: str = _FINDING_ID,
) -> dict[str, Any]:
    from venruk.app.scan_service import _build_attack_path_block
    report = _make_report(limits_hit=limits_hit, diagnostics=diagnostics, finding_id=finding_id)
    block = _build_attack_path_block(report, attack_paths=[])
    assert block is not None
    return block


def _ga1_baseline_block() -> dict[str, Any]:
    """GA-1 era block — no node_locations, no observability fields."""
    return {
        "schema_version": "attack_paths.v1",
        "entrypoints": [],
        "attack_paths": [],
        "finding_meta": {
            _FINDING_ID: {
                "finding_id": _FINDING_ID,
                "status": "unreachable",
                "confidence": "HIGH",
                "entrypoint_ids": [],
                "attack_path_ids": [],
                "unresolved_call_count": 0,
                "analysis_version": "reachability.v2",
            }
        },
        "stats": {
            "entrypoints": 0,
            "attack_paths": 0,
            "findings_analyzed": 1,
            "findings_reachable": 0,
            "findings_unreachable": 1,
            "findings_unknown": 0,
            "unresolved_calls": 0,
        },
    }


def _pre_fix_block() -> dict[str, Any]:
    """Block from a scan before this fix — has node_locations but no observability."""
    b = _ga1_baseline_block()
    b["node_locations"] = {}
    return b


# ---------------------------------------------------------------------------
# Phase 1 — RED: prove fields absent today
# ---------------------------------------------------------------------------

class TestRedPhaseCharacterization:
    """Prove GA-3A observability fields are absent from block output today."""

    def test_OB_R1_limits_hit_absent_from_block(self):
        """RED: limits_hit not in _build_attack_path_block() output today."""
        block = _build_block(limits_hit=_BASELINE_LIMITS_HIT)
        assert "limits_hit" in block, (
            "GA-3A-OBS: limits_hit must be persisted in attack_paths.v1"
        )

    def test_OB_R2_finding_diagnostics_absent_from_block(self):
        """RED: finding_diagnostics not in block output today."""
        block = _build_block()
        assert "finding_diagnostics" in block, (
            "GA-3A-OBS: finding_diagnostics must be persisted in attack_paths.v1"
        )

    def test_OB_R3_analysis_complete_absent_from_block(self):
        """RED: analysis_complete not in block output today."""
        block = _build_block()
        assert "analysis_complete" in block, (
            "GA-3A-OBS: analysis_complete must be persisted in attack_paths.v1"
        )

    def test_OB_R4_attack_paths_block_has_limits_hit_attribute(self):
        """RED: AttackPathsBlock must have limits_hit field."""
        from venruk.intelligence.attack_path_loader import AttackPathsBlock
        field_names = {f.name for f in dc_fields(AttackPathsBlock)}
        assert "limits_hit" in field_names, (
            "AttackPathsBlock must have a limits_hit field"
        )

    def test_OB_R5_attack_paths_block_has_finding_diagnostics_attribute(self):
        """RED: AttackPathsBlock must have finding_diagnostics field."""
        from venruk.intelligence.attack_path_loader import AttackPathsBlock
        field_names = {f.name for f in dc_fields(AttackPathsBlock)}
        assert "finding_diagnostics" in field_names, (
            "AttackPathsBlock must have a finding_diagnostics field"
        )

    def test_OB_R6_attack_paths_block_has_analysis_complete_attribute(self):
        """RED: AttackPathsBlock must have analysis_complete field."""
        from venruk.intelligence.attack_path_loader import AttackPathsBlock
        field_names = {f.name for f in dc_fields(AttackPathsBlock)}
        assert "analysis_complete" in field_names, (
            "AttackPathsBlock must have an analysis_complete field"
        )


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: serialisation contract
# ---------------------------------------------------------------------------

class TestSerialisation:
    """Group OB-S: _build_attack_path_block() produces new fields."""

    def test_OB_S1_limits_hit_present(self):
        block = _build_block()
        assert "limits_hit" in block

    def test_OB_S2_finding_diagnostics_present(self):
        block = _build_block()
        assert "finding_diagnostics" in block

    def test_OB_S3_analysis_complete_present(self):
        block = _build_block()
        assert "analysis_complete" in block

    def test_OB_S4_analysis_complete_false_when_limits_hit(self):
        block = _build_block(limits_hit=_BASELINE_LIMITS_HIT)
        assert block["analysis_complete"] is False

    def test_OB_S5_analysis_complete_true_when_no_limits(self):
        block = _build_block(limits_hit={})
        assert block["analysis_complete"] is True

    def test_OB_S6_block_json_serialisable_with_new_fields(self):
        block = _build_block(limits_hit=_BASELINE_LIMITS_HIT)
        serialised = json.dumps(block)
        parsed = json.loads(serialised)
        assert "limits_hit" in parsed
        assert "finding_diagnostics" in parsed
        assert "analysis_complete" in parsed

    def test_OB_S7_limits_hit_reflects_exact_flags(self):
        limits = {"max_total_attack_paths_hit": True, "entrypoints_skipped": 5}
        block = _build_block(limits_hit=limits)
        assert block["limits_hit"]["max_total_attack_paths_hit"] is True
        assert block["limits_hit"]["entrypoints_skipped"] == 5

    def test_OB_S8_finding_diagnostics_one_record_per_finding(self):
        diags = {
            "f-001": _make_diag("f-001"),
            "f-002": _make_diag("f-002"),
        }
        report = _make_report(diagnostics=diags)
        from venruk.app.scan_service import _build_attack_path_block
        block = _build_attack_path_block(report, attack_paths=[])
        assert block is not None
        assert set(block["finding_diagnostics"].keys()) == {"f-001", "f-002"}

    def test_OB_S9_finding_diagnostics_contains_expected_keys(self):
        block = _build_block()
        diag = block["finding_diagnostics"][_FINDING_ID]
        assert "depth_limit_hit" in diag
        assert "hard_gaps_in_scope" in diag
        assert "entrypoints_checked" in diag


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: loader round-trip
# ---------------------------------------------------------------------------

class TestLoaderRoundTrip:
    """Group OB-L: load_attack_paths_block() correctly deserialises new fields."""

    def _round_trip(self, limits_hit=None, diagnostics=None) -> "AttackPathsBlock":
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        block = _build_block(limits_hit=limits_hit, diagnostics=diagnostics)
        return load_attack_paths_block({"attack_paths": block})

    def test_OB_L1_limits_hit_flags_survive(self):
        loaded = self._round_trip(limits_hit=_BASELINE_LIMITS_HIT)
        assert loaded is not None
        assert loaded.limits_hit.get("max_total_attack_paths_hit") is True
        assert loaded.limits_hit.get("max_entrypoints_bfs_hit") is True

    def test_OB_L2_depth_limit_hit_survives(self):
        loaded = self._round_trip()
        assert loaded is not None
        diag = loaded.finding_diagnostics.get(_FINDING_ID)
        assert diag is not None
        assert diag.depth_limit_hit is True

    def test_OB_L3_hard_gaps_survives(self):
        loaded = self._round_trip()
        diag = loaded.finding_diagnostics[_FINDING_ID]
        assert diag.hard_gaps_in_scope == 2

    def test_OB_L4_analysis_complete_survives(self):
        loaded_with_limits = self._round_trip(limits_hit=_BASELINE_LIMITS_HIT)
        assert loaded_with_limits is not None
        assert loaded_with_limits.analysis_complete is False

        loaded_no_limits = self._round_trip(limits_hit={})
        assert loaded_no_limits is not None
        assert loaded_no_limits.analysis_complete is True

    def test_OB_L5_finding_diagnostics_returns_objects(self):
        loaded = self._round_trip()
        assert loaded is not None
        diag = loaded.finding_diagnostics.get(_FINDING_ID)
        assert isinstance(diag, FindingDiagnostics)
        assert diag.finding_id == _FINDING_ID


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: backward compatibility
# ---------------------------------------------------------------------------

class TestBackwardCompatibility:
    """Group OB-C: old blocks (pre-fix) load safely with correct defaults."""

    def _load(self, raw_block: dict) -> "AttackPathsBlock | None":
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        return load_attack_paths_block({"attack_paths": raw_block})

    def test_OB_C1_old_block_limits_hit_defaults_empty_dict(self):
        loaded = self._load(_pre_fix_block())
        assert loaded is not None
        assert loaded.limits_hit == {}

    def test_OB_C2_old_block_finding_diagnostics_defaults_empty_dict(self):
        loaded = self._load(_pre_fix_block())
        assert loaded is not None
        assert loaded.finding_diagnostics == {}

    def test_OB_C3_old_block_analysis_complete_defaults_true(self):
        """Old scans are assumed complete (conservative default)."""
        loaded = self._load(_pre_fix_block())
        assert loaded is not None
        assert loaded.analysis_complete is True

    def test_OB_C4_schema_version_unchanged(self):
        block = _build_block()
        assert block["schema_version"] == "attack_paths.v1"

    def test_OB_C5_ga1_baseline_block_still_loads(self):
        """GA-1 era block (no node_locations, no observability) loads cleanly."""
        loaded = self._load(_ga1_baseline_block())
        assert loaded is not None
        assert loaded.limits_hit == {}
        assert loaded.finding_diagnostics == {}
        assert loaded.analysis_complete is True
        assert loaded.node_locations == {}


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: forced guardrail integration tests
# ---------------------------------------------------------------------------

class TestForcedGuardrailIntegration:
    """
    Group OB-I: verify that guardrail-triggered limits_hit and analysis_complete
    are correctly persisted when _build_attack_path_block is called with a
    report that has limits_hit populated.
    """

    def test_OB_I1_max_total_paths_hit_produces_analysis_complete_false(self):
        """Simulate max_total_attack_paths guardrail firing."""
        from venruk.app.scan_service import _build_attack_path_block
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        limits = {"max_total_attack_paths_hit": True, "entrypoints_skipped": 0}
        report = _make_report(limits_hit=limits)
        block = _build_attack_path_block(report, attack_paths=[])
        assert block is not None
        assert block["analysis_complete"] is False

        loaded = load_attack_paths_block({"attack_paths": block})
        assert loaded is not None
        assert loaded.analysis_complete is False
        assert loaded.limits_hit.get("max_total_attack_paths_hit") is True

    def test_OB_I2_max_entrypoints_bfs_hit_persisted(self):
        """Simulate max_entrypoints_bfs guardrail firing."""
        from venruk.app.scan_service import _build_attack_path_block
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        limits = {"max_entrypoints_bfs_hit": True, "entrypoints_skipped": 150}
        report = _make_report(limits_hit=limits)
        block = _build_attack_path_block(report, attack_paths=[])
        assert block is not None
        assert block["limits_hit"]["max_entrypoints_bfs_hit"] is True
        assert block["limits_hit"]["entrypoints_skipped"] == 150

        loaded = load_attack_paths_block({"attack_paths": block})
        assert loaded is not None
        assert loaded.limits_hit["max_entrypoints_bfs_hit"] is True

    def test_OB_I3_no_limits_analysis_complete_true(self):
        """Normal scan with no guardrails fired → analysis_complete True."""
        from venruk.app.scan_service import _build_attack_path_block
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        report = _make_report(limits_hit={})
        block = _build_attack_path_block(report, attack_paths=[])
        assert block is not None
        assert block["analysis_complete"] is True

        loaded = load_attack_paths_block({"attack_paths": block})
        assert loaded is not None
        assert loaded.analysis_complete is True


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: non-regression
# ---------------------------------------------------------------------------

class TestNonRegression:
    """Group OB-N: existing block fields unchanged by new fields."""

    def _block_and_loaded(self):
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        block = _build_block()
        loaded = load_attack_paths_block({"attack_paths": block})
        return block, loaded

    def test_OB_N1_attack_paths_list_unchanged(self):
        block, loaded = self._block_and_loaded()
        assert "attack_paths" in block
        assert isinstance(block["attack_paths"], list)
        assert loaded is not None
        assert isinstance(loaded.attack_paths, list)

    def test_OB_N2_finding_meta_dict_unchanged(self):
        block, loaded = self._block_and_loaded()
        assert "finding_meta" in block
        assert isinstance(block["finding_meta"], dict)
        assert loaded is not None
        assert isinstance(loaded.finding_meta, dict)
        meta = loaded.finding_meta.get(_FINDING_ID)
        assert meta is not None
        assert meta.status == ReachabilityStatus.UNREACHABLE

    def test_OB_N3_node_locations_unchanged(self):
        block, loaded = self._block_and_loaded()
        assert "node_locations" in block
        assert loaded is not None
        assert isinstance(loaded.node_locations, dict)

    def test_OB_N4_stats_unchanged(self):
        block, loaded = self._block_and_loaded()
        assert "stats" in block
        assert loaded is not None
        assert "findings_unreachable" in loaded.stats

    def test_OB_N5_schema_version_unchanged(self):
        block, _ = self._block_and_loaded()
        assert block["schema_version"] == "attack_paths.v1"

    def test_OB_N6_existing_keys_all_present(self):
        """Every key from pre-fix schema is still present."""
        block, _ = self._block_and_loaded()
        required = {
            "schema_version", "entrypoints", "attack_paths",
            "finding_meta", "stats", "node_locations",
        }
        for k in required:
            assert k in block, f"Pre-existing key '{k}' must still be present"
