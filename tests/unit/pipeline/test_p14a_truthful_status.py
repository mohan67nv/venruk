"""
P1.4a — Truthful Stage Status Reporting characterization tests.

TDD: written BEFORE the implementation.

After P1.4a:

1.  RiskStage writes context.stage_diagnostics["risk"]["status"] = "skipped"
    when context.graph is None.
2.  RiskStage writes context.stage_diagnostics["risk"]["status"] = "failed"
    when _run_analysis() raises an exception that is caught internally.
3.  EnrichmentStage writes context.stage_diagnostics["enrichment"]["status"] = "skipped"
    when context.findings is empty.
4.  EnrichmentStage writes context.stage_diagnostics["enrichment"]["status"] = "failed"
    when _run_enrichment() raises an exception that is caught internally.
5.  ScanPipeline.execute() respects a pre-written stage_diagnostics entry and
    does NOT overwrite it with "success".
6.  Normal success path still produces "success" (unchanged from P1.4).
7.  Exception-propagating stages still record "failed" (unchanged from P1.4).

Invariants
----------
- schema_version stays "pipeline.v1" (no bump).
- All three statuses ("success", "skipped", "failed") are valid string values.
- duration_ms is always present, always non-negative.
- No existing metadata keys are disturbed.

Groups
------
Group 1: RiskStage skipped status            — 3 tests
Group 2: RiskStage failed status             — 3 tests
Group 3: EnrichmentStage skipped status      — 3 tests
Group 4: EnrichmentStage failed status       — 3 tests
Group 5: ScanPipeline honours pre-written    — 3 tests
Group 6: Non-regression — success unchanged  — 2 tests

Total: 17 tests
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanMode,
    Severity,
)
from codecto.pipeline.context import PipelineContext
from codecto.pipeline.pipeline import ScanPipeline
from codecto.plugins.registry import PluginRegistry


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _ctx(tmp_path: Path) -> PipelineContext:
    return PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )


def _make_finding(fid: str = "F001") -> Finding:
    return Finding(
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


def _risk_ctx_no_graph(tmp_path: Path) -> PipelineContext:
    """Minimal context that triggers RiskStage's graph-is-None skip path."""
    ctx = _ctx(tmp_path)
    ctx.graph = None
    return ctx


def _risk_ctx_with_graph(tmp_path: Path) -> PipelineContext:
    """Context with a real (empty) graph so RiskStage runs analysis."""
    from codecto.intelligence.graph import KnowledgeGraph
    ctx = _ctx(tmp_path)
    ctx.graph = KnowledgeGraph()
    ctx.findings = [_make_finding()]
    return ctx


def _enrichment_ctx_no_findings(tmp_path: Path) -> PipelineContext:
    """Context with empty findings that triggers EnrichmentStage's skip path."""
    from codecto.intelligence.graph import KnowledgeGraph
    ctx = _ctx(tmp_path)
    ctx.graph = KnowledgeGraph()
    ctx.findings = []
    return ctx


def _enrichment_ctx_with_findings(tmp_path: Path) -> PipelineContext:
    """Context with findings so EnrichmentStage runs normally."""
    from codecto.intelligence.graph import KnowledgeGraph
    ctx = _ctx(tmp_path)
    ctx.graph = KnowledgeGraph()
    ctx.findings = [_make_finding()]
    return ctx


# ──────────────────────────────────────────────────────────────────────────────
# Group 1: RiskStage skipped status
# ──────────────────────────────────────────────────────────────────────────────

class TestRiskStageSkipped:

    def test_risk_stage_sets_skipped_status_when_graph_is_none(
        self, tmp_path: Path
    ) -> None:
        """
        When context.graph is None, RiskStage.run() must write
        stage_diagnostics["risk"]["status"] = "skipped" before returning.
        """
        from codecto.stages.risk import RiskStage

        ctx = _risk_ctx_no_graph(tmp_path)
        RiskStage().run(ctx)

        diag = ctx.stage_diagnostics.get("risk", {})
        assert diag.get("status") == "skipped", (
            f"Expected status='skipped' when graph is None, got {diag.get('status')!r}. "
            "P1.4a: RiskStage must write stage_diagnostics['risk']['status'] = 'skipped' "
            "before returning on the graph-is-None path."
        )

    def test_risk_stage_skipped_has_duration_ms(self, tmp_path: Path) -> None:
        """duration_ms must be present even on the skipped path."""
        from codecto.stages.risk import RiskStage

        ctx = _risk_ctx_no_graph(tmp_path)
        RiskStage().run(ctx)

        diag = ctx.stage_diagnostics.get("risk", {})
        assert "duration_ms" in diag, (
            "stage_diagnostics['risk']['duration_ms'] missing on skipped path."
        )
        assert diag["duration_ms"] >= 0

    def test_pipeline_reflects_skipped_status_for_risk(
        self, tmp_path: Path
    ) -> None:
        """
        When ScanPipeline runs RiskStage with a None graph, the pipeline must
        NOT overwrite RiskStage's self-written 'skipped' with 'success'.
        """
        from codecto.stages.risk import RiskStage

        ctx = _risk_ctx_no_graph(tmp_path)
        pipeline = ScanPipeline([RiskStage()])
        pipeline.execute(ctx)

        status = ctx.stage_diagnostics.get("risk", {}).get("status")
        assert status == "skipped", (
            f"ScanPipeline overwrote RiskStage's 'skipped' with {status!r}. "
            "The pipeline must honour a stage-provided status."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 2: RiskStage failed status
# ──────────────────────────────────────────────────────────────────────────────

class TestRiskStageFailed:

    def test_risk_stage_sets_failed_status_on_analysis_exception(
        self, tmp_path: Path
    ) -> None:
        """
        When _run_analysis() raises and is caught internally, RiskStage must
        write stage_diagnostics["risk"]["status"] = "failed".
        """
        from codecto.stages.risk import RiskStage

        ctx = _risk_ctx_with_graph(tmp_path)

        with patch.object(
            RiskStage,
            "_run_analysis",
            side_effect=RuntimeError("synthetic analysis failure"),
        ):
            RiskStage().run(ctx)  # must NOT raise

        diag = ctx.stage_diagnostics.get("risk", {})
        assert diag.get("status") == "failed", (
            f"Expected status='failed' when _run_analysis() raises, "
            f"got {diag.get('status')!r}."
        )

    def test_risk_stage_failed_has_duration_ms(self, tmp_path: Path) -> None:
        from codecto.stages.risk import RiskStage

        ctx = _risk_ctx_with_graph(tmp_path)
        with patch.object(
            RiskStage, "_run_analysis",
            side_effect=RuntimeError("boom"),
        ):
            RiskStage().run(ctx)

        diag = ctx.stage_diagnostics.get("risk", {})
        assert "duration_ms" in diag
        assert diag["duration_ms"] >= 0

    def test_pipeline_reflects_failed_status_for_risk(
        self, tmp_path: Path
    ) -> None:
        """
        ScanPipeline must honour the 'failed' status written by RiskStage
        when analysis fails internally (exception swallowed).
        """
        from codecto.stages.risk import RiskStage

        ctx = _risk_ctx_with_graph(tmp_path)
        with patch.object(
            RiskStage, "_run_analysis",
            side_effect=RuntimeError("boom"),
        ):
            pipeline = ScanPipeline([RiskStage()])
            pipeline.execute(ctx)

        status = ctx.stage_diagnostics.get("risk", {}).get("status")
        assert status == "failed", (
            f"ScanPipeline overwrote RiskStage's 'failed' with {status!r}."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 3: EnrichmentStage skipped status
# ──────────────────────────────────────────────────────────────────────────────

class TestEnrichmentStageSkipped:

    def test_enrichment_stage_sets_skipped_status_when_no_findings(
        self, tmp_path: Path
    ) -> None:
        """
        When context.findings is empty, EnrichmentStage.run() must write
        stage_diagnostics["enrichment"]["status"] = "skipped".
        """
        from codecto.stages.enrichment import EnrichmentStage

        ctx = _enrichment_ctx_no_findings(tmp_path)
        EnrichmentStage().run(ctx)

        diag = ctx.stage_diagnostics.get("enrichment", {})
        assert diag.get("status") == "skipped", (
            f"Expected status='skipped' when no findings, got {diag.get('status')!r}. "
            "P1.4a: EnrichmentStage must write 'skipped' when context.findings is empty."
        )

    def test_enrichment_stage_skipped_has_duration_ms(
        self, tmp_path: Path
    ) -> None:
        from codecto.stages.enrichment import EnrichmentStage

        ctx = _enrichment_ctx_no_findings(tmp_path)
        EnrichmentStage().run(ctx)

        diag = ctx.stage_diagnostics.get("enrichment", {})
        assert "duration_ms" in diag
        assert diag["duration_ms"] >= 0

    def test_pipeline_reflects_skipped_status_for_enrichment(
        self, tmp_path: Path
    ) -> None:
        from codecto.stages.enrichment import EnrichmentStage

        ctx = _enrichment_ctx_no_findings(tmp_path)
        pipeline = ScanPipeline([EnrichmentStage()])
        pipeline.execute(ctx)

        status = ctx.stage_diagnostics.get("enrichment", {}).get("status")
        assert status == "skipped", (
            f"ScanPipeline overwrote EnrichmentStage's 'skipped' with {status!r}."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 4: EnrichmentStage failed status
# ──────────────────────────────────────────────────────────────────────────────

class TestEnrichmentStageFailed:

    def test_enrichment_stage_sets_failed_status_on_exception(
        self, tmp_path: Path
    ) -> None:
        """
        When _run_enrichment() raises and is caught internally, EnrichmentStage
        must write stage_diagnostics["enrichment"]["status"] = "failed".
        """
        from codecto.stages.enrichment import EnrichmentStage

        ctx = _enrichment_ctx_with_findings(tmp_path)

        with patch.object(
            EnrichmentStage,
            "_run_enrichment",
            side_effect=RuntimeError("synthetic enrichment failure"),
        ):
            EnrichmentStage().run(ctx)  # must NOT raise

        diag = ctx.stage_diagnostics.get("enrichment", {})
        assert diag.get("status") == "failed", (
            f"Expected status='failed' when _run_enrichment() raises, "
            f"got {diag.get('status')!r}."
        )

    def test_enrichment_stage_failed_has_duration_ms(
        self, tmp_path: Path
    ) -> None:
        from codecto.stages.enrichment import EnrichmentStage

        ctx = _enrichment_ctx_with_findings(tmp_path)
        with patch.object(
            EnrichmentStage, "_run_enrichment",
            side_effect=RuntimeError("boom"),
        ):
            EnrichmentStage().run(ctx)

        diag = ctx.stage_diagnostics.get("enrichment", {})
        assert "duration_ms" in diag
        assert diag["duration_ms"] >= 0

    def test_pipeline_reflects_failed_status_for_enrichment(
        self, tmp_path: Path
    ) -> None:
        from codecto.stages.enrichment import EnrichmentStage

        ctx = _enrichment_ctx_with_findings(tmp_path)
        with patch.object(
            EnrichmentStage, "_run_enrichment",
            side_effect=RuntimeError("boom"),
        ):
            pipeline = ScanPipeline([EnrichmentStage()])
            pipeline.execute(ctx)

        status = ctx.stage_diagnostics.get("enrichment", {}).get("status")
        assert status == "failed", (
            f"ScanPipeline overwrote EnrichmentStage's 'failed' with {status!r}."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 5: ScanPipeline honours pre-written stage diagnostics
# ──────────────────────────────────────────────────────────────────────────────

class TestPipelineHonoursStageDiagnostics:
    """
    The pipeline must check whether a stage already wrote its own diagnostic
    entry and NOT overwrite it with "success".
    """

    def _make_self_writing_stage(self, status: str):
        """Return a stage that writes its own diagnostic before returning."""
        class SelfWritingStage:
            @property
            def name(self) -> str:
                return "self-writer"

            def run(self, ctx: PipelineContext) -> PipelineContext:
                import time
                ctx.stage_diagnostics["self-writer"] = {
                    "duration_ms": 0.0,
                    "status": status,
                }
                return ctx

        return SelfWritingStage()

    def test_pipeline_does_not_overwrite_self_written_skipped(
        self, tmp_path: Path
    ) -> None:
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([self._make_self_writing_stage("skipped")])
        pipeline.execute(ctx)

        status = ctx.stage_diagnostics.get("self-writer", {}).get("status")
        assert status == "skipped", (
            f"Pipeline overwrote stage-written 'skipped' with {status!r}. "
            "ScanPipeline must honour an existing stage_diagnostics entry."
        )

    def test_pipeline_does_not_overwrite_self_written_failed(
        self, tmp_path: Path
    ) -> None:
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([self._make_self_writing_stage("failed")])
        pipeline.execute(ctx)

        status = ctx.stage_diagnostics.get("self-writer", {}).get("status")
        assert status == "failed", (
            f"Pipeline overwrote stage-written 'failed' with {status!r}."
        )

    def test_pipeline_still_adds_duration_ms_when_status_prewritten(
        self, tmp_path: Path
    ) -> None:
        """
        When the pipeline honours a pre-written status, it must still update
        duration_ms with the authoritative wall-clock elapsed time.
        The stage-written duration_ms is typically 0.0 (sentinel); the pipeline
        replaces it with the real measurement.
        """
        ctx = _ctx(tmp_path)
        pipeline = ScanPipeline([self._make_self_writing_stage("skipped")])
        pipeline.execute(ctx)

        diag = ctx.stage_diagnostics.get("self-writer", {})
        # The pipeline must update duration_ms to the real elapsed time.
        # We can only check it is present and non-negative here.
        assert "duration_ms" in diag
        assert isinstance(diag["duration_ms"], (int, float))
        assert diag["duration_ms"] >= 0


# ──────────────────────────────────────────────────────────────────────────────
# Group 6: Non-regression — success path unchanged
# ──────────────────────────────────────────────────────────────────────────────

class TestSuccessPathUnchanged:

    def test_normal_risk_stage_run_still_reports_success(
        self, tmp_path: Path
    ) -> None:
        """A normal RiskStage run (graph present, no exception) must still produce 'success'."""
        from codecto.stages.risk import RiskStage

        ctx = _risk_ctx_with_graph(tmp_path)
        RiskStage().run(ctx)

        status = ctx.stage_diagnostics.get("risk", {}).get("status")
        # RiskStage does not write diagnostics on the normal path (handled by pipeline)
        # so after running standalone (without ScanPipeline), diagnostics may be absent.
        # With ScanPipeline, it should be "success".
        pipeline = ScanPipeline([RiskStage()])
        ctx2 = _risk_ctx_with_graph(tmp_path)
        pipeline.execute(ctx2)
        assert ctx2.stage_diagnostics.get("risk", {}).get("status") == "success", (
            "Normal RiskStage run via pipeline must still produce 'success'."
        )

    def test_full_scan_pipeline_metadata_has_all_statuses(
        self, tmp_path: Path
    ) -> None:
        """
        After a full ScanService.scan(), metadata['pipeline']['stages'] must have
        exactly "success", "skipped", or "failed" for every stage — never None.
        """
        from codecto.app.scan_service import ScanService

        result = ScanService(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        ).scan()

        stages = result.metadata.get("pipeline", {}).get("stages", {})
        valid_statuses = {"success", "skipped", "failed"}
        for name, diag in stages.items():
            status = diag.get("status")
            assert status in valid_statuses, (
                f"Stage {name!r} has invalid status {status!r}. "
                f"Must be one of {valid_statuses}."
            )

        # Verify JSON-serialisable after P1.4a
        try:
            json.dumps(result.metadata.get("pipeline"))
        except (TypeError, ValueError) as exc:
            pytest.fail(f"metadata['pipeline'] not JSON-serialisable after P1.4a: {exc}")
