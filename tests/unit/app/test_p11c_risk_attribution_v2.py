"""
P1.1c — metadata["risk_attribution_v2"] characterization tests.

TDD: written BEFORE the implementation.

After P1.1c, ScanService.scan() must populate:

  metadata["risk_attribution_v2"] = {
      "schema_version": "risk_attribution_v2.v1",
      "findings_scope": "scanner_findings_only",
      "owners": {
          "<owner>": {
              "reachable_findings": int,
              "unreachable_findings": int,
              "unknown_findings": int,
              "not_analyzed_findings": int,
              "attack_path_count": int,
              "total_findings": int,
              "risk_score": float,
          }
      }
  }

The source is context.risk_attribution_report (produced by RiskStage).
No re-calculation occurs.  The key is omitted entirely when the report is None.

Contract
--------
1.  Key present after a normal ScanService.scan().
2.  Key absent when context.risk_attribution_report is None.
3.  schema_version == "risk_attribution_v2.v1".
4.  findings_scope == "scanner_findings_only".
5.  Per-owner dict contains exactly the seven approved fields and no others.
6.  owner_node_id, evidence, severity_weight, blast_radius_services are EXCLUDED.
7.  No RiskRecord list exposed.
8.  Owner counts match OwnerRiskSummary values on context.risk_attribution_report.
9.  attack_path_count is correct.
10. metadata["risk_attribution"] (legacy) is untouched.
11. metadata["risk_attribution_v2"] is JSON-serialisable.
12. Pure helper _build_risk_attribution_v2_summary is importable and testable.

Groups
------
Group 1: key presence / absence            — 3 tests
Group 2: top-level schema fields            — 3 tests
Group 3: per-owner field whitelist/blacklist — 4 tests
Group 4: value correctness                  — 3 tests
Group 5: non-regression                    — 2 tests

Total: 15 tests
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanResult,
    Severity,
)


# ──────────────────────────────────────────────────────────────────────────────
# Shared helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_finding(fid: str, owner: str | None = None) -> Finding:
    f = Finding(
        id=fid,
        title="test",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="src/a.py", start_line=1, end_line=1),
        rule_id="T-001",
        scanner="sast",
    )
    f.owner = owner
    return f


def _svc(tmp_path: Path):
    from codecto.app.scan_service import ScanService
    from codecto.core.config import CodeCTOConfig
    from codecto.plugins.registry import PluginRegistry
    return ScanService(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )


def _scan(tmp_path: Path):
    return _svc(tmp_path).scan()


def _make_fake_report(owners: dict[str, dict]):
    """
    Build a minimal RiskAttributionReport from a plain dict of owner→field dicts.
    Used for unit-testing the pure helper without a full scan.
    """
    from codecto.intelligence.risk_attribution_models import (
        OwnerRiskSummary,
        RiskAttributionReport,
    )
    summaries = {}
    for owner, vals in owners.items():
        summaries[owner] = OwnerRiskSummary(
            owner=owner,
            owner_node_id=f"team:{owner}",
            critical=vals.get("critical", 0),
            high=vals.get("high", 0),
            medium=vals.get("medium", 0),
            low=vals.get("low", 0),
            info=vals.get("info", 0),
            total_findings=vals.get("total_findings", 0),
            risk_score=vals.get("risk_score", 0.0),
            blast_radius_services=vals.get("blast_radius_services", 0),
            reachable_findings=vals.get("reachable_findings", 0),
            unreachable_findings=vals.get("unreachable_findings", 0),
            unknown_findings=vals.get("unknown_findings", 0),
            not_analyzed_findings=vals.get("not_analyzed_findings", 0),
            attack_path_count=vals.get("attack_path_count", 0),
        )
    return RiskAttributionReport(owner_summaries=summaries, records=())


# ──────────────────────────────────────────────────────────────────────────────
# Group 1: key presence / absence
# ──────────────────────────────────────────────────────────────────────────────

class TestKeyPresence:

    def test_key_present_after_scan(self, tmp_path: Path) -> None:
        """After ScanService.scan(), metadata['risk_attribution_v2'] must exist."""
        result = _scan(tmp_path)
        assert "risk_attribution_v2" in result.metadata, (
            "metadata['risk_attribution_v2'] is missing after ScanService.scan(). "
            "P1.1c: ScanService must write this key when "
            "context.risk_attribution_report is available."
        )
        assert isinstance(result.metadata["risk_attribution_v2"], dict)

    def test_key_absent_when_report_is_none(self, tmp_path: Path) -> None:
        """
        When context.risk_attribution_report is None the key must be omitted
        entirely (not set to None or {}).
        """
        from codecto.pipeline.pipeline import ScanPipeline
        from codecto.intelligence.graph import KnowledgeGraph

        def _no_report_execute(ctx):
            ctx.graph = KnowledgeGraph()
            ctx.reachability_report = None
            ctx.attack_path_summary = None
            ctx.attack_paths = []
            ctx.entrypoints = []
            ctx.risk_attribution_report = None   # ← the absence we test
            ctx.ownership_build_result = None
            ctx.manifest = None
            ctx.scanner_names = []
            ctx.original_source_files = []
            return ctx

        with patch.object(ScanPipeline, "execute", side_effect=_no_report_execute):
            result = _svc(tmp_path).scan()

        assert "risk_attribution_v2" not in result.metadata, (
            "metadata['risk_attribution_v2'] must be omitted when "
            "context.risk_attribution_report is None."
        )

    def test_helper_returns_none_for_none_report(self) -> None:
        """
        Unit-test the pure helper directly:
        _build_risk_attribution_v2_summary(None) must return None.
        """
        from codecto.app.scan_service import _build_risk_attribution_v2_summary  # P1.1c symbol
        result = _build_risk_attribution_v2_summary(None)
        assert result is None, (
            "_build_risk_attribution_v2_summary(None) must return None."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 2: top-level schema fields
# ──────────────────────────────────────────────────────────────────────────────

class TestTopLevelSchema:

    def _v2(self, tmp_path: Path) -> dict:
        result = _scan(tmp_path)
        assert "risk_attribution_v2" in result.metadata
        return result.metadata["risk_attribution_v2"]

    def test_schema_version_is_correct(self, tmp_path: Path) -> None:
        v2 = self._v2(tmp_path)
        assert v2.get("schema_version") == "risk_attribution_v2.v1", (
            f"Expected schema_version 'risk_attribution_v2.v1', "
            f"got {v2.get('schema_version')!r}"
        )

    def test_findings_scope_is_scanner_findings_only(self, tmp_path: Path) -> None:
        v2 = self._v2(tmp_path)
        assert v2.get("findings_scope") == "scanner_findings_only", (
            f"Expected findings_scope 'scanner_findings_only', "
            f"got {v2.get('findings_scope')!r}"
        )

    def test_owners_key_is_a_dict(self, tmp_path: Path) -> None:
        v2 = self._v2(tmp_path)
        assert "owners" in v2, "metadata['risk_attribution_v2'] must contain 'owners' key."
        assert isinstance(v2["owners"], dict), (
            f"owners must be a dict, got {type(v2['owners']).__name__}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 3: per-owner field whitelist / blacklist
# ──────────────────────────────────────────────────────────────────────────────

class TestOwnerFieldContract:
    """
    Verify that exactly the seven approved fields are present per owner,
    and that banned fields are never exposed.
    """

    _APPROVED_FIELDS = {
        "reachable_findings",
        "unreachable_findings",
        "unknown_findings",
        "not_analyzed_findings",
        "attack_path_count",
        "total_findings",
        "risk_score",
    }

    _BANNED_FIELDS = {
        "owner_node_id",       # graph implementation detail
        "evidence",            # internal provenance
        "severity_weight",     # scoring internal
        "blast_radius_services",  # already in legacy key
        "critical",            # already in legacy key
        "high",                # already in legacy key
        "medium",              # already in legacy key
        "low",                 # already in legacy key
        "info",                # already in legacy key
        "records",             # RiskRecord list — must never appear
        "owner",               # redundant (already the dict key)
    }

    def _get_owners_dict(self) -> dict:
        """Unit-test via the pure helper with a controlled fake report."""
        from codecto.app.scan_service import _build_risk_attribution_v2_summary
        report = _make_fake_report({
            "@team-alpha": {
                "total_findings": 5, "risk_score": 40.0,
                "reachable_findings": 2, "unreachable_findings": 1,
                "unknown_findings": 2, "not_analyzed_findings": 0,
                "attack_path_count": 3,
                "blast_radius_services": 7,   # must not appear in output
                "critical": 1, "high": 2, "medium": 1, "low": 1, "info": 0,
            }
        })
        result = _build_risk_attribution_v2_summary(report)
        assert result is not None
        return result["owners"]

    def test_all_approved_fields_present(self) -> None:
        owners = self._get_owners_dict()
        assert owners, "owners dict must have at least one entry."
        owner_dict = next(iter(owners.values()))
        missing = self._APPROVED_FIELDS - set(owner_dict.keys())
        assert not missing, (
            f"Per-owner dict is missing approved fields: {missing}"
        )

    def test_no_banned_fields_present(self) -> None:
        owners = self._get_owners_dict()
        owner_dict = next(iter(owners.values()))
        leaked = self._BANNED_FIELDS & set(owner_dict.keys())
        assert not leaked, (
            f"Per-owner dict contains banned fields: {leaked}. "
            "owner_node_id, evidence, severity_weight, blast_radius_services, "
            "and severity breakdowns must NOT be exposed."
        )

    def test_no_records_key_at_any_level(self) -> None:
        """RiskRecord list must never appear anywhere in risk_attribution_v2."""
        from codecto.app.scan_service import _build_risk_attribution_v2_summary
        report = _make_fake_report({"@team": {"total_findings": 1, "risk_score": 8.0}})
        result = _build_risk_attribution_v2_summary(report)
        assert result is not None
        assert "records" not in result, (
            "Top-level 'records' key must not appear in risk_attribution_v2."
        )
        for owner_data in result.get("owners", {}).values():
            assert "records" not in owner_data, (
                f"Per-owner 'records' key must not appear: {owner_data}"
            )

    def test_exactly_seven_fields_per_owner(self) -> None:
        """Each owner entry must have exactly the seven approved fields — no more."""
        owners = self._get_owners_dict()
        owner_dict = next(iter(owners.values()))
        extra = set(owner_dict.keys()) - self._APPROVED_FIELDS
        assert not extra, (
            f"Per-owner dict has unexpected extra fields: {extra}. "
            "Only the seven approved fields are permitted in V1."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 4: value correctness
# ──────────────────────────────────────────────────────────────────────────────

class TestValueCorrectness:

    def test_owner_counts_match_report(self) -> None:
        """
        The per-owner values must be identical to what OwnerRiskSummary holds.
        We inject known values and verify passthrough with no transformation.
        """
        from codecto.app.scan_service import _build_risk_attribution_v2_summary

        report = _make_fake_report({
            "@auth-team": {
                "total_findings": 7,
                "risk_score": 56.0,
                "reachable_findings": 3,
                "unreachable_findings": 2,
                "unknown_findings": 1,
                "not_analyzed_findings": 1,
                "attack_path_count": 5,
            },
            "@infra-team": {
                "total_findings": 2,
                "risk_score": 16.0,
                "reachable_findings": 0,
                "unreachable_findings": 0,
                "unknown_findings": 2,
                "not_analyzed_findings": 0,
                "attack_path_count": 0,
            },
        })

        result = _build_risk_attribution_v2_summary(report)
        assert result is not None
        owners = result["owners"]

        assert "@auth-team" in owners
        a = owners["@auth-team"]
        assert a["total_findings"] == 7
        assert a["risk_score"] == pytest.approx(56.0)
        assert a["reachable_findings"] == 3
        assert a["unreachable_findings"] == 2
        assert a["unknown_findings"] == 1
        assert a["not_analyzed_findings"] == 1
        assert a["attack_path_count"] == 5

        assert "@infra-team" in owners
        b = owners["@infra-team"]
        assert b["total_findings"] == 2
        assert b["attack_path_count"] == 0

    def test_attack_path_count_is_correct(self) -> None:
        """attack_path_count is taken directly from OwnerRiskSummary — no recalculation."""
        from codecto.app.scan_service import _build_risk_attribution_v2_summary

        report = _make_fake_report({
            "@team-x": {
                "attack_path_count": 9,
                "total_findings": 3,
                "risk_score": 24.0,
            }
        })
        result = _build_risk_attribution_v2_summary(report)
        assert result is not None
        assert result["owners"]["@team-x"]["attack_path_count"] == 9

    def test_empty_owners_produces_empty_owners_dict(self) -> None:
        """When a scan has no findings the owners dict must be {} not absent."""
        from codecto.app.scan_service import _build_risk_attribution_v2_summary
        from codecto.intelligence.risk_attribution_models import RiskAttributionReport

        empty_report = RiskAttributionReport(owner_summaries={}, records=())
        result = _build_risk_attribution_v2_summary(empty_report)
        assert result is not None
        assert result["owners"] == {}


# ──────────────────────────────────────────────────────────────────────────────
# Group 5: non-regression
# ──────────────────────────────────────────────────────────────────────────────

class TestNonRegression:

    def test_legacy_risk_attribution_key_unchanged(self, tmp_path: Path) -> None:
        """
        metadata['risk_attribution'] must be identical before and after P1.1c.
        The new key must not shadow, replace, or modify the legacy key.
        """
        result = _scan(tmp_path)
        assert "risk_attribution" in result.metadata, (
            "legacy metadata['risk_attribution'] disappeared — regression."
        )
        legacy = result.metadata["risk_attribution"]
        assert isinstance(legacy, dict)
        # The legacy key is flat: { owner_name: {critical, high, ...} }
        # It must NOT have schema_version, findings_scope, or owners sub-key.
        assert "schema_version" not in legacy, (
            "Legacy risk_attribution must not gain schema_version — "
            "that belongs only in risk_attribution_v2."
        )
        assert "owners" not in legacy, (
            "Legacy risk_attribution must not gain an 'owners' sub-key."
        )

    def test_risk_attribution_v2_is_json_serialisable(self, tmp_path: Path) -> None:
        """
        metadata['risk_attribution_v2'] must survive json.dumps without error.
        No enum, datetime, dataclass, or graph objects.
        """
        result = _scan(tmp_path)
        assert "risk_attribution_v2" in result.metadata

        try:
            serialised = json.dumps(result.metadata["risk_attribution_v2"])
        except (TypeError, ValueError) as exc:
            pytest.fail(
                f"metadata['risk_attribution_v2'] is not JSON-serialisable: {exc}"
            )
        reparsed = json.loads(serialised)
        assert reparsed["schema_version"] == "risk_attribution_v2.v1"
        assert "owners" in reparsed
