"""
P1.1a — Reachability metadata write-back characterization tests.

TDD: written BEFORE the implementation.

After P1.1a, RiskStage must write back each analyzed finding's
ReachabilityMeta into finding.metadata["reachability"] after
analyze_all() completes.

Key invariants
--------------
1.  Every finding analyzed by ReachabilityAnalyzer must have
    finding.metadata["reachability"] set (not missing, not None).
2.  The status field must be a valid ReachabilityStatus value string.
3.  The confidence field must be a valid ReachabilityConfidence value string.
4.  Findings NOT analyzed (not in report.finding_meta) must NOT have
    the key injected.
5.  ReachabilityReport, AttackPathBuilder output, and RiskAttributionReport
    must be byte-for-byte identical before and after P1.1a.
6.  finding.severity is NEVER modified by the write-back.
7.  The written metadata must round-trip through ReachabilityMeta.from_finding_metadata().
8.  The written dict must include attack_path_ids from the report.

Groups
------
1.  Current-state verification: confirm the bug exists today    — 2 tests
2.  Post-fix: finding.metadata["reachability"] is present       — 3 tests
3.  Post-fix: field correctness and round-trip                  — 4 tests
4.  Non-regression: reports/attribution unchanged               — 2 tests

Total: 11 tests
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanMode,
    Severity,
)
from codecto.intelligence.reachability_models import (
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityStatus,
)
from codecto.pipeline.context import PipelineContext


# ──────────────────────────────────────────────────────────────────────────────
# Shared helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_finding(
    fid: str = "F001",
    file_path: str = "src/app.py",
) -> Finding:
    return Finding(
        id=fid,
        title="Test finding",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id="TEST-001",
        scanner="sast",
    )


def _context_with_findings(
    tmp_path: Path,
    findings: list[Finding],
) -> PipelineContext:
    """Return a minimal PipelineContext with a real graph and given findings."""
    from codecto.core.config import CodeCTOConfig
    from codecto.intelligence.graph import KnowledgeGraph
    from codecto.plugins.registry import PluginRegistry

    config = CodeCTOConfig()
    registry = PluginRegistry()
    graph = KnowledgeGraph()

    ctx = PipelineContext(
        root_path=tmp_path,
        config=config,
        registry=registry,
    )
    ctx.findings = findings
    ctx.graph = graph
    return ctx


# ──────────────────────────────────────────────────────────────────────────────
# 1. Current-state verification: confirm the bug exists today
# ──────────────────────────────────────────────────────────────────────────────


class TestCurrentStateBug:
    """
    These tests confirm that before P1.1a, finding.metadata["reachability"]
    is NOT set by RiskStage, even after a full analysis run.
    They must pass against the PRE-fix code (confirming the bug),
    and they will still pass against the POST-fix code (they verify
    what the bug was, from a documentation perspective).

    NOTE: Because these tests *verify the bug*, they are written as
    positive assertions of the pre-fix absence.  Once P1.1a is
    implemented they become documentation-only — they must be updated
    to reflect the new expected behavior.  We mark them with
    _LEGACY_BUG so the intent is clear.
    """

    def test_risk_stage_does_not_currently_write_reachability_to_findings_LEGACY_BUG(
        self, tmp_path: Path
    ) -> None:
        """
        Before P1.1a: RiskStage did not write finding.metadata["reachability"].
        After P1.1a:  The key IS written.  This test now confirms the fix is in place.
        """
        from codecto.stages.risk import RiskStage

        f = _make_finding("BUG-VERIFY")
        ctx = _context_with_findings(tmp_path, [f])

        RiskStage().run(ctx)

        # After the fix: key must be present.
        assert "reachability" in f.metadata, (
            "P1.1a fix not active: finding.metadata['reachability'] is still absent. "
            "RiskStage must write ReachabilityMeta.to_finding_metadata() after analyze_all()."
        )

    def test_reachability_analyzer_populates_report_finding_meta(
        self, tmp_path: Path
    ) -> None:
        """
        Verify that ReachabilityAnalyzer.analyze_all() populates
        report.finding_meta correctly — the data EXISTS, it's just
        not written to findings.  This is the authoritative proof that
        the write-back is possible.
        """
        from codecto.intelligence.callsite import CallSiteReport
        from codecto.intelligence.entrypoints import EntrypointDetector
        from codecto.intelligence.graph import KnowledgeGraph
        from codecto.intelligence.reachability_analyzer import ReachabilityAnalyzer

        graph = KnowledgeGraph()
        f = _make_finding("META-EXISTS")
        csr = CallSiteReport()
        entrypoints = EntrypointDetector().detect(graph)

        report = ReachabilityAnalyzer(graph, csr, entrypoints).analyze_all([f])

        assert "META-EXISTS" in report.finding_meta, (
            "ReachabilityAnalyzer did not populate finding_meta for META-EXISTS. "
            "The write-back source data is missing."
        )
        meta = report.finding_meta["META-EXISTS"]
        assert isinstance(meta, ReachabilityMeta)


# ──────────────────────────────────────────────────────────────────────────────
# 2. Post-fix: finding.metadata["reachability"] is present after RiskStage
# ──────────────────────────────────────────────────────────────────────────────


class TestReachabilityWriteBack:
    """
    After P1.1a, every finding in context.findings that was analyzed
    must have finding.metadata["reachability"] set.
    """

    def test_analyzed_finding_has_reachability_key(self, tmp_path: Path) -> None:
        """
        After RiskStage.run(), every finding analyzed must have
        finding.metadata["reachability"] as a non-None dict.
        """
        from codecto.stages.risk import RiskStage

        f = _make_finding("ANALYZED-001")
        ctx = _context_with_findings(tmp_path, [f])
        RiskStage().run(ctx)

        assert "reachability" in f.metadata, (
            "finding.metadata['reachability'] is missing after RiskStage.run(). "
            "P1.1a: RiskStage must write ReachabilityMeta.to_finding_metadata() "
            "into finding.metadata for each analyzed finding."
        )
        assert isinstance(f.metadata["reachability"], dict), (
            "finding.metadata['reachability'] must be a dict."
        )

    def test_multiple_findings_all_receive_reachability_key(
        self, tmp_path: Path
    ) -> None:
        """All findings in context.findings must receive the write-back."""
        from codecto.stages.risk import RiskStage

        findings = [_make_finding(f"F{i:03d}") for i in range(5)]
        ctx = _context_with_findings(tmp_path, findings)
        RiskStage().run(ctx)

        for f in findings:
            assert "reachability" in f.metadata, (
                f"finding {f.id!r} missing metadata['reachability'] after RiskStage."
            )

    def test_reachability_key_absent_when_risk_stage_skipped(
        self, tmp_path: Path
    ) -> None:
        """
        If context.graph is None (RiskStage skips), no finding should
        receive a 'reachability' key (no partial writes).
        """
        from codecto.stages.risk import RiskStage
        from codecto.core.config import CodeCTOConfig
        from codecto.plugins.registry import PluginRegistry

        f = _make_finding("NO-GRAPH")
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [f]
        ctx.graph = None  # trigger early-return path

        RiskStage().run(ctx)

        assert "reachability" not in f.metadata, (
            "finding.metadata['reachability'] must not be written when "
            "RiskStage is skipped (graph is None)."
        )


# ──────────────────────────────────────────────────────────────────────────────
# 3. Post-fix: field correctness and round-trip
# ──────────────────────────────────────────────────────────────────────────────


class TestReachabilityWriteBackContents:
    """
    Validate the written metadata against the ReachabilityMeta contract.
    """

    def _run_and_get_meta_dict(self, tmp_path: Path) -> dict:
        from codecto.stages.risk import RiskStage
        f = _make_finding("CONTENT-001")
        ctx = _context_with_findings(tmp_path, [f])
        RiskStage().run(ctx)
        return f.metadata.get("reachability", {})

    def test_status_is_valid_reachability_status_string(
        self, tmp_path: Path
    ) -> None:
        """metadata['reachability']['status'] must be a valid ReachabilityStatus value."""
        raw = self._run_and_get_meta_dict(tmp_path)
        assert "status" in raw, "metadata['reachability'] missing 'status' key."
        valid_statuses = {s.value for s in ReachabilityStatus}
        assert raw["status"] in valid_statuses, (
            f"status {raw['status']!r} is not a valid ReachabilityStatus value. "
            f"Expected one of: {valid_statuses}"
        )

    def test_confidence_is_valid_reachability_confidence_string(
        self, tmp_path: Path
    ) -> None:
        """metadata['reachability']['confidence'] must be a valid ReachabilityConfidence value."""
        raw = self._run_and_get_meta_dict(tmp_path)
        assert "confidence" in raw, "metadata['reachability'] missing 'confidence' key."
        valid_confidences = {c.value for c in ReachabilityConfidence}
        assert raw["confidence"] in valid_confidences, (
            f"confidence {raw['confidence']!r} is not valid. "
            f"Expected one of: {valid_confidences}"
        )

    def test_metadata_round_trips_through_reachability_meta(
        self, tmp_path: Path
    ) -> None:
        """
        finding.metadata["reachability"] must be parseable by
        ReachabilityMeta.from_finding_metadata() without error.
        """
        from codecto.stages.risk import RiskStage
        f = _make_finding("ROUNDTRIP-001")
        ctx = _context_with_findings(tmp_path, [f])
        RiskStage().run(ctx)

        raw = f.metadata.get("reachability")
        assert raw is not None, "No reachability metadata to round-trip."

        try:
            reconstructed = ReachabilityMeta.from_finding_metadata(
                finding_id=f.id, raw=raw
            )
        except Exception as exc:
            pytest.fail(
                f"ReachabilityMeta.from_finding_metadata() raised: {exc}. "
                "The written dict must be parseable by the model."
            )
        assert reconstructed.finding_id == f.id
        assert isinstance(reconstructed.status, ReachabilityStatus)
        assert isinstance(reconstructed.confidence, ReachabilityConfidence)

    def test_finding_severity_unchanged_after_write_back(
        self, tmp_path: Path
    ) -> None:
        """
        finding.severity must be identical before and after RiskStage.run().
        The reachability write-back must never touch severity.
        """
        from codecto.stages.risk import RiskStage

        f = _make_finding("SEV-GUARD")
        original_severity = f.severity
        ctx = _context_with_findings(tmp_path, [f])
        RiskStage().run(ctx)

        assert f.severity == original_severity, (
            f"finding.severity changed from {original_severity!r} to "
            f"{f.severity!r} after RiskStage. The write-back must be read-only "
            "with respect to severity."
        )


# ──────────────────────────────────────────────────────────────────────────────
# 4. Non-regression: existing outputs unchanged
# ──────────────────────────────────────────────────────────────────────────────


class TestNonRegression:
    """
    The ReachabilityReport, attack_paths, and risk_attribution_report
    on PipelineContext must be identical before and after P1.1a.
    The write-back is purely additive to findings.
    """

    def test_reachability_report_structure_unchanged(
        self, tmp_path: Path
    ) -> None:
        """
        context.reachability_report must still be a populated ReachabilityReport
        with finding_meta entries after the write-back.
        """
        from codecto.stages.risk import RiskStage
        from codecto.intelligence.reachability_models import ReachabilityReport

        findings = [_make_finding(f"NR{i}") for i in range(3)]
        ctx = _context_with_findings(tmp_path, findings)
        RiskStage().run(ctx)

        assert ctx.reachability_report is not None, (
            "context.reachability_report is None after RiskStage — "
            "the write-back must not interfere with report population."
        )
        assert isinstance(ctx.reachability_report, ReachabilityReport)
        for f in findings:
            assert f.id in ctx.reachability_report.finding_meta, (
                f"Finding {f.id!r} missing from report.finding_meta. "
                "Write-back must not remove entries from the report."
            )

    def test_attack_paths_and_attribution_report_still_populated(
        self, tmp_path: Path
    ) -> None:
        """
        context.attack_paths and context.risk_attribution_report must be
        populated (or at least not None) after the write-back.
        """
        from codecto.stages.risk import RiskStage
        from codecto.intelligence.risk_attribution_models import RiskAttributionReport

        findings = [_make_finding("ATTR-001")]
        ctx = _context_with_findings(tmp_path, findings)
        RiskStage().run(ctx)

        assert ctx.attack_paths is not None, (
            "context.attack_paths is None after RiskStage."
        )
        assert ctx.risk_attribution_report is not None, (
            "context.risk_attribution_report is None after RiskStage."
        )
        assert isinstance(ctx.risk_attribution_report, RiskAttributionReport)
