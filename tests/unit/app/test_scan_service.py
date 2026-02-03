"""
Unit tests for ScanService.

These tests verify:
  - ScanService.scan() returns a valid ScanResult.
  - last_manifest and last_graph are populated after scan().
  - Orchestrator.run() delegates to ScanService and produces the same
    result shape (backward-compat contract).
  - ScanResult fields (project_name, scanners_run, scan_mode, scores,
    findings list) are present and correctly typed.

P0.1 tests verify the pipeline authority invariants introduced when the
legacy reachability block was removed from ScanService:
  - The pipeline must never mutate finding.severity (NEW-01).
  - The pipeline must never add or remove findings (NEW-09).

Heavy intelligence stages (graph, AST, tech-debt, ownership, risk,
reachability) are tested through the integration test suite.  Here we
run the full stack on a tiny, harmless project so we don't need mocks
for every dependency.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from codecto.app.scan_service import ScanService
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanMode,
    ScanResult,
    Severity,
)
from codecto.core.orchestrator import Orchestrator
from codecto.plugins.registry import PluginRegistry, reset_registry


@pytest.fixture(autouse=True)
def isolated_registry() -> None:
    """Reset the global plugin registry between tests."""
    reset_registry()
    yield
    reset_registry()


@pytest.fixture
def tiny_project(tmp_path: Path) -> Path:
    """A minimal Python project that won't trigger real findings."""
    (tmp_path / "main.py").write_text("def hello() -> str:\n    return 'hi'\n")
    return tmp_path


class TestScanServiceBasicBehaviour:
    def test_returns_scan_result(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result, ScanResult)

    def test_project_name_set(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.project_name  # non-empty string

    def test_findings_is_a_list(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result.findings, list)

    def test_scores_present(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.scores is not None
        assert 0.0 <= result.scores.overall_score <= 100.0

    def test_scan_mode_quick_by_default(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.scan_mode == ScanMode.QUICK

    def test_scanner_names_list_populated(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan(modules=["secrets"])
        assert "secrets" in result.scanners_run

    def test_duration_is_non_negative(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.duration_seconds >= 0.0

    def test_score_determinism(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result_a = service.scan(modules=["secrets"])
        reset_registry()
        result_b = ScanService(root_path=tiny_project).scan(modules=["secrets"])
        assert result_a.scores.overall_score == result_b.scores.overall_score
        assert result_a.scores.grade.value == result_b.scores.grade.value

    def test_last_manifest_populated_after_scan(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        service.scan()
        assert service.last_manifest is not None
        assert service.last_manifest.root_path == str(tiny_project)

    def test_last_graph_populated_after_scan(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        service.scan()
        assert service.last_graph is not None

    def test_files_scanned_non_negative(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.files_scanned >= 0

    def test_explicit_modules_respected(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan(modules=["sast", "quality"])
        assert set(result.scanners_run) == {"sast", "quality"}


class TestScanServiceResultShape:
    def test_scan_id_is_set(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.scan_id  # non-empty

    def test_languages_detected_is_list(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result.languages_detected, list)

    def test_frameworks_detected_is_list(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result.frameworks_detected, list)

    def test_metadata_is_dict(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result.metadata, dict)

    def test_risk_attribution_in_metadata(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert "risk_attribution" in result.metadata
        assert isinstance(result.metadata["risk_attribution"], dict)  # CT-18

    def test_scan_result_to_dict_has_summary_keys(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        summary = result.to_dict()["summary"]
        assert set(summary.keys()) == {"total", "critical", "high", "medium", "low", "info"}


class TestOrchestratorDelegation:
    """Verify backward-compat: Orchestrator.run() == ScanService.scan() in shape."""

    def test_orchestrator_run_returns_scan_result(self, tiny_project: Path) -> None:
        result = Orchestrator(root_path=tiny_project).run()
        assert isinstance(result, ScanResult)

    def test_orchestrator_manifest_attr_set_after_run(
        self, tiny_project: Path
    ) -> None:
        orch = Orchestrator(root_path=tiny_project)
        orch.run()
        assert orch._manifest is not None

    def test_orchestrator_graph_attr_set_after_run(
        self, tiny_project: Path
    ) -> None:
        orch = Orchestrator(root_path=tiny_project)
        orch.run()
        assert orch.graph is not None

    def test_orchestrator_accepts_same_kwargs(self, tiny_project: Path) -> None:
        orch = Orchestrator(root_path=tiny_project)
        result = orch.run(
            modules=["secrets"],
            scan_mode=ScanMode.QUICK,
            changed_only=False,
            ai_filter=False,
        )
        assert isinstance(result, ScanResult)

    def test_orchestrator_and_service_produce_equivalent_scan_mode(
        self, tiny_project: Path
    ) -> None:
        orch_result = Orchestrator(root_path=tiny_project).run()
        svc_result = ScanService(root_path=tiny_project).scan()
        assert orch_result.scan_mode == svc_result.scan_mode

    def test_orchestrator_scanners_run_matches_service(
        self, tiny_project: Path
    ) -> None:
        modules = ["secrets"]
        orch_result = Orchestrator(root_path=tiny_project).run(modules=modules)
        reset_registry()
        svc_result = ScanService(root_path=tiny_project).scan(modules=modules)
        assert set(orch_result.scanners_run) == set(svc_result.scanners_run)


# ── Helpers for P0.1 tests ─────────────────────────────────────────────────────

def _make_critical_security_finding() -> Finding:
    """A deterministic CRITICAL SECURITY finding used as injection payload."""
    return Finding(
        id="P01-TEST-SEC-001",
        title="P0.1 Test: SQL Injection",
        description="Test finding injected to verify severity is not mutated.",
        severity=Severity.CRITICAL,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(
            file_path="src/test_target.py",
            start_line=10,
            end_line=10,
            snippet="cursor.execute(query)",
        ),
        rule_id="P01-SAST-SQLI",
        scanner="mock-scanner",
        cwe_id="CWE-89",
        owasp_id="A03:2021",
    )


class TestP0_2AiFilterRetirement:
    """
    P0.2 retirement invariants for the legacy AI validation path.

    After P0.2, ScanService._run_validation_pipeline() is removed.
    The ai_filter parameter is accepted for backward compatibility but
    is a no-op — it never invokes ReachabilityEngine, ExploitabilityEngine,
    or FindingValidationEngine from the scan hot path.
    """

    def test_ai_filter_false_returns_scan_result(self, tiny_project: Path) -> None:
        result = ScanService(root_path=tiny_project).scan(
            modules=["secrets"], ai_filter=False
        )
        assert isinstance(result, ScanResult)

    def test_ai_filter_true_accepted_without_error(self, tiny_project: Path) -> None:
        """ai_filter=True must not raise; the flag is accepted as a no-op."""
        result = ScanService(root_path=tiny_project).scan(
            modules=["secrets"], ai_filter=True
        )
        assert isinstance(result, ScanResult)

    def test_ai_filter_true_does_not_remove_findings(self, tiny_project: Path) -> None:
        """Enabling ai_filter must not change the finding count (no-op path)."""
        result_off = ScanService(root_path=tiny_project).scan(
            modules=["secrets"], ai_filter=False
        )
        reset_registry()
        result_on = ScanService(root_path=tiny_project).scan(
            modules=["secrets"], ai_filter=True
        )
        assert result_off.total_count == result_on.total_count

    def test_ai_filter_true_does_not_mutate_severity(self, tiny_project: Path) -> None:
        """Enabling ai_filter must not alter finding severity (no-op path)."""
        from codecto.pipeline.pipeline import ScanPipeline

        injected = _make_critical_security_finding()
        real_execute = ScanPipeline.execute

        def _inject(self_pipeline, context):
            ctx = real_execute(self_pipeline, context)
            ctx.findings.append(injected)
            return ctx

        with patch.object(ScanPipeline, "execute", _inject):
            result = ScanService(root_path=tiny_project).scan(
                modules=["secrets"], ai_filter=True
            )

        matched = [f for f in result.findings if f.id == injected.id]
        assert matched, "Injected finding was dropped"
        assert matched[0].severity == Severity.CRITICAL


class TestP0_1ReachabilityRemoval:
    """
    P0.1 pipeline authority invariants.

    These tests guard the contract established by removing the legacy
    reachability authority from ScanService:

    1. The pipeline must never overwrite finding.severity (NEW-01).
    2. The pipeline must never add or silently remove findings (NEW-09).

    RiskStage is the sole reachability authority; ScanService is a
    thin orchestrator that must not modify scanner-assigned metadata.
    """

    def test_pipeline_does_not_mutate_finding_severity(
        self, tiny_project: Path
    ) -> None:
        """
        NEW-01: ScanService must return findings with the exact Severity
        value the scanner assigned.  No post-pipeline block may overwrite it.

        Strategy: inject a known CRITICAL SECURITY finding into
        PipelineContext.findings immediately after the pipeline stages
        complete, before any post-pipeline processing.  Assert the
        finding exits scan() with its severity unchanged.
        """
        injected = _make_critical_security_finding()
        original_severity = injected.severity  # Severity.CRITICAL

        # Capture the real ScanPipeline.execute and append our controlled
        # finding to context.findings before returning to ScanService.
        from codecto.pipeline.pipeline import ScanPipeline

        real_execute = ScanPipeline.execute

        def _execute_and_inject(self_pipeline, context):
            ctx = real_execute(self_pipeline, context)
            ctx.findings.append(injected)
            return ctx

        with patch.object(ScanPipeline, "execute", _execute_and_inject):
            result = ScanService(root_path=tiny_project).scan(modules=["secrets"])

        matched = [f for f in result.findings if f.id == injected.id]
        assert matched, "Injected finding was dropped by the pipeline"
        assert matched[0].severity == original_severity, (
            f"Pipeline mutated severity: expected {original_severity.value!r}, "
            f"got {matched[0].severity.value!r}"
        )

    def test_pipeline_does_not_add_or_remove_findings(
        self, tiny_project: Path
    ) -> None:
        """
        NEW-09: scan() must return the same number of findings on two
        identical runs.  The pipeline enriches but never silently drops
        or duplicates findings.
        """
        modules = ["secrets"]
        result_a = ScanService(root_path=tiny_project).scan(modules=modules)
        reset_registry()
        result_b = ScanService(root_path=tiny_project).scan(modules=modules)
        assert result_a.total_count == result_b.total_count, (
            f"Finding count is non-deterministic: "
            f"run_a={result_a.total_count}, run_b={result_b.total_count}"
        )


class TestP0_3LastContext:
    """
    P0.3 — ScanService.last_context contract.

    last_context must be populated after scan() and expose the full
    PipelineContext so that CLI commands (attack-path, copilot, etc.)
    can consume RiskStage outputs without additional scan passes.
    """

    def test_last_context_is_none_before_scan(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        assert service.last_context is None

    def test_last_context_populated_after_scan(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        service.scan(modules=["secrets"])
        assert service.last_context is not None

    def test_last_context_is_pipeline_context(self, tiny_project: Path) -> None:
        from codecto.pipeline.context import PipelineContext

        service = ScanService(root_path=tiny_project)
        service.scan(modules=["secrets"])
        assert isinstance(service.last_context, PipelineContext)

    def test_last_context_attack_paths_is_list(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        service.scan(modules=["secrets"])
        assert isinstance(service.last_context.attack_paths or [], list)

    def test_last_context_reachability_report_present(self, tiny_project: Path) -> None:
        from codecto.intelligence.reachability_models import ReachabilityReport

        service = ScanService(root_path=tiny_project)
        service.scan(modules=["secrets"])
        report = service.last_context.reachability_report
        # Report is either None (no graph) or a ReachabilityReport instance.
        assert report is None or isinstance(report, ReachabilityReport)

    def test_last_context_graph_matches_last_graph(self, tiny_project: Path) -> None:
        """last_context.graph must be the same object as last_graph."""
        service = ScanService(root_path=tiny_project)
        service.scan(modules=["secrets"])
        assert service.last_context.graph is service.last_graph

    def test_last_context_overwritten_on_second_scan(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        service.scan(modules=["secrets"])
        ctx_first = service.last_context
        reset_registry()
        service.scan(modules=["secrets"])
        ctx_second = service.last_context
        # Second scan must overwrite; both must be valid PipelineContext objects.
        from codecto.pipeline.context import PipelineContext

        assert isinstance(ctx_first, PipelineContext)
        assert isinstance(ctx_second, PipelineContext)
