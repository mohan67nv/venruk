"""
P1.1b — ScanResult.metadata intelligence summaries.

TDD: written BEFORE the implementation.

After P1.1b, ScanService.scan() must populate two new keys inside
ScanResult.metadata:

  metadata["reachability"]  — derived from context.reachability_report
                               and context.attack_path_summary
  metadata["ownership"]     — computed from ScanResult.findings

Contract
--------
1.  metadata["reachability"] key present when context.reachability_report
    exists; absent (or None) when RiskStage was skipped.
2.  metadata["reachability"] fields match the approved V1 schema exactly.
3.  metadata["ownership"] always present after a scan.
4.  metadata["ownership"] counts are correct.
5.  metadata["ownership"] treats Unknown/None owners as "without owner".
6.  Existing metadata["risk_attribution"] key is untouched.
7.  ScanResult.metadata serialises cleanly with json.dumps (no unserializable).
8.  Direct ScanResult construction without context produces no reachability key.

Groups
------
Group 1: reachability summary presence          — 3 tests
Group 2: reachability summary field correctness — 4 tests
Group 3: ownership summary correctness           — 4 tests
Group 4: backward-compatibility / non-regression — 3 tests

Total: 14 tests
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanMode,
    ScanResult,
    Severity,
)


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_finding(
    fid: str = "F001",
    owner: str | None = None,
    file_path: str = "src/app.py",
) -> Finding:
    f = Finding(
        id=fid,
        title="test finding",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id="TEST-001",
        scanner="sast",
    )
    f.owner = owner
    return f


def _minimal_scan_result(
    findings: list[Finding] | None = None,
    metadata: dict | None = None,
) -> ScanResult:
    """ScanResult constructed directly (outside ScanService) — control group."""
    return ScanResult(
        project_name="test-project",
        findings=findings or [],
        metadata=metadata or {},
    )


# ──────────────────────────────────────────────────────────────────────────────
# Group 1: reachability summary presence
# ──────────────────────────────────────────────────────────────────────────────

class TestReachabilitySummaryPresence:

    def test_reachability_summary_absent_on_bare_scan_result(self) -> None:
        """
        A ScanResult built without ScanService must NOT have
        metadata['reachability'].  No implicit injection on construction.
        """
        result = _minimal_scan_result()
        assert "reachability" not in result.metadata, (
            "metadata['reachability'] must not be injected at ScanResult "
            "construction time — only ScanService.scan() may write it."
        )

    def test_reachability_summary_present_after_scan_service(
        self, tmp_path: Path
    ) -> None:
        """
        After ScanService.scan(), when RiskStage ran successfully,
        metadata['reachability'] must be a non-None dict.
        """
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        from codecto.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()

        assert "reachability" in result.metadata, (
            "metadata['reachability'] is missing after ScanService.scan(). "
            "P1.1b: ScanService must write the reachability summary when "
            "context.reachability_report is available."
        )
        assert isinstance(result.metadata["reachability"], dict)

    def test_reachability_summary_absent_when_risk_stage_skipped(
        self, tmp_path: Path
    ) -> None:
        """
        When context.reachability_report is None (e.g. graph was empty or
        RiskStage was skipped), metadata['reachability'] must NOT be written.
        """
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )

        # Patch the pipeline to produce a context with no reachability_report.
        original_execute = svc.__class__.__dict__.get("scan")

        class _NoRiskContext:
            pass

        with patch(
            "codecto.app.scan_service.ScanPipeline.execute",
            side_effect=_make_empty_context_execute(tmp_path),
        ):
            result = svc.scan()

        assert result.metadata.get("reachability") is None or \
               "reachability" not in result.metadata, (
            "metadata['reachability'] must not be written when "
            "context.reachability_report is None."
        )


def _make_empty_context_execute(tmp_path: Path):
    """
    Return a side_effect function for ScanPipeline.execute that yields a
    minimal PipelineContext with no graph and no reachability_report.
    """
    from codecto.intelligence.graph import KnowledgeGraph

    def _execute(context):  # patching the instance method; mock passes context only
        context.graph = KnowledgeGraph()
        context.reachability_report = None
        context.attack_path_summary = None
        context.attack_paths = []
        context.entrypoints = []
        context.risk_attribution_report = None
        context.ownership_build_result = None
        context.manifest = None
        context.scanner_names = []
        context.original_source_files = []
        return context

    return _execute


# ──────────────────────────────────────────────────────────────────────────────
# Group 2: reachability summary field correctness
# ──────────────────────────────────────────────────────────────────────────────

class TestReachabilitySummaryFields:
    """
    Verify the precise schema of metadata['reachability'] against the
    approved V1 spec.
    """

    _REQUIRED_KEYS = {
        "schema_version",
        "entrypoints_detected",
        "findings_analyzed",
        "findings_reachable",
        "findings_unreachable",
        "findings_unknown",
        "attack_paths_total",
        "attack_paths_max_length",
        "attack_paths_min_length",
        "entrypoints_used",
        "unresolved_calls",
    }

    def _get_reachability_summary(self, tmp_path: Path) -> dict:
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        from codecto.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()
        assert "reachability" in result.metadata, (
            "Prerequisite: metadata['reachability'] must exist."
        )
        return result.metadata["reachability"]

    def test_schema_version_is_reachability_v1(self, tmp_path: Path) -> None:
        summary = self._get_reachability_summary(tmp_path)
        assert summary.get("schema_version") == "reachability.v1", (
            f"schema_version must be 'reachability.v1', got {summary.get('schema_version')!r}"
        )

    def test_all_required_keys_present(self, tmp_path: Path) -> None:
        summary = self._get_reachability_summary(tmp_path)
        missing = self._REQUIRED_KEYS - set(summary.keys())
        assert not missing, (
            f"metadata['reachability'] is missing required keys: {missing}"
        )

    def test_all_numeric_fields_are_non_negative_integers(
        self, tmp_path: Path
    ) -> None:
        summary = self._get_reachability_summary(tmp_path)
        integer_keys = self._REQUIRED_KEYS - {"schema_version"}
        for key in integer_keys:
            val = summary.get(key)
            assert isinstance(val, int), (
                f"metadata['reachability'][{key!r}] must be int, got {type(val).__name__}"
            )
            assert val >= 0, (
                f"metadata['reachability'][{key!r}] must be >= 0, got {val}"
            )

    def test_findings_counts_sum_to_findings_analyzed(
        self, tmp_path: Path
    ) -> None:
        """
        findings_reachable + findings_unreachable + findings_unknown
        must equal findings_analyzed.
        """
        summary = self._get_reachability_summary(tmp_path)
        total = (
            summary.get("findings_reachable", 0)
            + summary.get("findings_unreachable", 0)
            + summary.get("findings_unknown", 0)
        )
        analyzed = summary.get("findings_analyzed", -1)
        assert total == analyzed, (
            f"findings_reachable({summary.get('findings_reachable')}) + "
            f"findings_unreachable({summary.get('findings_unreachable')}) + "
            f"findings_unknown({summary.get('findings_unknown')}) "
            f"= {total} but findings_analyzed = {analyzed}. "
            "The three verdict counts must sum to findings_analyzed."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 3: ownership summary correctness
# ──────────────────────────────────────────────────────────────────────────────

class TestOwnershipSummary:

    def _get_ownership_summary(self, tmp_path: Path) -> dict:
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        from codecto.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()
        assert "ownership" in result.metadata, (
            "Prerequisite: metadata['ownership'] must exist after scan."
        )
        return result.metadata["ownership"]

    def test_ownership_summary_present_after_scan(self, tmp_path: Path) -> None:
        """metadata['ownership'] must always be written by ScanService."""
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        from codecto.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()
        assert "ownership" in result.metadata, (
            "metadata['ownership'] is missing after ScanService.scan()."
        )
        assert isinstance(result.metadata["ownership"], dict)

    def test_ownership_summary_schema_version(self, tmp_path: Path) -> None:
        summary = self._get_ownership_summary(tmp_path)
        assert summary.get("schema_version") == "ownership.v1", (
            f"schema_version must be 'ownership.v1', got {summary.get('schema_version')!r}"
        )

    def test_ownership_counts_correct_with_known_findings(self) -> None:
        """
        Unit-test the summary computation directly by injecting known findings
        into a ScanResult and computing the summary manually.

        findings_with_owner = findings where finding.owner is truthy and
                               not 'Unknown'.
        findings_without_owner = the rest.
        unique_owners = len({owner for owner where owner is truthy/not Unknown}).
        """
        findings = [
            _make_finding("F001", owner="team-alpha"),
            _make_finding("F002", owner="team-alpha"),  # duplicate owner
            _make_finding("F003", owner="team-beta"),
            _make_finding("F004", owner=None),           # no owner
            _make_finding("F005", owner="Unknown"),      # explicit unknown
        ]

        summary = _compute_ownership_summary(findings)

        assert summary["findings_with_owner"] == 3, (
            f"Expected 3 findings with owner, got {summary['findings_with_owner']}"
        )
        assert summary["findings_without_owner"] == 2, (
            f"Expected 2 findings without owner, got {summary['findings_without_owner']}"
        )
        assert summary["unique_owners"] == 2, (
            f"Expected 2 unique owners (team-alpha, team-beta), "
            f"got {summary['unique_owners']}"
        )

    def test_ownership_summary_handles_all_unknown(self) -> None:
        """Edge case: all findings have no owner — counts are valid."""
        findings = [
            _make_finding("F001", owner=None),
            _make_finding("F002", owner="Unknown"),
        ]
        summary = _compute_ownership_summary(findings)

        assert summary["findings_with_owner"] == 0
        assert summary["findings_without_owner"] == 2
        assert summary["unique_owners"] == 0


def _compute_ownership_summary(findings: list[Finding]) -> dict:
    """
    Invoke the same pure logic that ScanService will use to build the
    ownership summary — factored out for unit-testing without I/O.

    This function is also the reference implementation used to verify
    P1.1b correctness without running a full scan.
    """
    from codecto.app.scan_service import _build_ownership_summary  # P1.1b symbol
    return _build_ownership_summary(findings)


# ──────────────────────────────────────────────────────────────────────────────
# Group 4: backward-compatibility / non-regression
# ──────────────────────────────────────────────────────────────────────────────

class TestBackwardCompatibility:

    def test_risk_attribution_key_unchanged(self, tmp_path: Path) -> None:
        """
        metadata['risk_attribution'] must still exist and be a dict after P1.1b.
        It must not be removed, renamed, or overwritten by the new summaries.
        """
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        from codecto.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()

        assert "risk_attribution" in result.metadata, (
            "metadata['risk_attribution'] was removed — this is a regression. "
            "P1.1b must not remove any existing metadata key."
        )
        assert isinstance(result.metadata["risk_attribution"], dict)

    def test_metadata_serialises_with_json_dumps(self, tmp_path: Path) -> None:
        """
        result.metadata must be fully JSON-serialisable (no datetime, enum,
        dataclass, or other non-serialisable types).
        """
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        from codecto.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()

        try:
            serialised = json.dumps(result.metadata)
        except (TypeError, ValueError) as exc:
            pytest.fail(
                f"result.metadata is not JSON-serialisable: {exc}. "
                "All metadata values must be primitive types (str, int, float, "
                "bool, list, dict, None)."
            )

        # Must round-trip
        reparsed = json.loads(serialised)
        assert isinstance(reparsed, dict)

    def test_new_metadata_keys_do_not_shadow_existing(self, tmp_path: Path) -> None:
        """
        The two new keys ('reachability', 'ownership') must not overwrite any
        pre-existing key that happens to share a name.
        """
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        from codecto.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()

        # The legacy risk_attribution key must not be clobbered.
        existing_keys = {"risk_attribution"}
        new_keys = {"reachability", "ownership"}
        overlap = existing_keys & new_keys
        assert not overlap, (
            f"New metadata keys overlap with existing keys: {overlap}. "
            "P1.1b keys must not shadow legacy keys."
        )
        for key in existing_keys:
            assert key in result.metadata, (
                f"Legacy key {key!r} disappeared from metadata after P1.1b."
            )
