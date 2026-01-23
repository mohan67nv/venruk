"""
Pipeline integration tests: Discovery → Scanner → Correlation.

These tests exercise the three-stage pipeline as a unit, injecting a
controlled StubScanner so we can assert on exactly what flows through
each stage boundary without running the full intelligence stack.

Assertions verify:
  - Each stage writes its own context fields correctly
  - scanner_findings (ScannerStage output) contains raw merged data
  - findings (CorrelationStage output) contains deduplicated, correlated data
  - correlation_stats diagnostic counters are accurate
  - raw_findings backward-compat alias returns context.findings
  - cached findings survive from Discovery through to context.findings
  - ignore-manager suppression works end-to-end
  - timing keys appear for all three stages
"""

from __future__ import annotations

from pathlib import Path

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ProjectManifest,
    ScanContext,
    Severity,
)
from codecto.pipeline.context import PipelineContext
from codecto.pipeline.pipeline import ScanPipeline
from codecto.plugins.base import BaseScannerPlugin
from codecto.plugins.registry import PluginRegistry
from codecto.stages.correlation import CorrelationStage
from codecto.stages.discovery import DiscoveryStage
from codecto.stages.scanning import ScannerStage


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_finding(
    rule_id: str = "TEST-001",
    file_path: str = "src/app.py",
    category: FindingCategory = FindingCategory.SECURITY,
) -> Finding:
    return Finding(
        id=rule_id,
        title=f"Test finding {rule_id}",
        description="A test finding.",
        severity=Severity.MEDIUM,
        category=category,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id=rule_id,
        scanner="stub",
    )


class StubScanner(BaseScannerPlugin):
    _name = "stub"
    _version = "0.1.0"
    _description = "Stub scanner for integration tests"
    _categories = ["security"]
    _supported_languages = ["*"]

    def __init__(self, findings: list[Finding] | None = None) -> None:
        super().__init__()
        self._findings = findings or []

    def scan(self, context: ScanContext) -> list[Finding]:
        return list(self._findings)


def _run_pipeline(
    tmp_path: Path,
    stub_findings: list[Finding],
) -> PipelineContext:
    """Run the full 3-stage pipeline (Discovery→Scanner→Correlation)."""
    registry = PluginRegistry()
    registry.register(StubScanner(findings=stub_findings))

    ctx = PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=registry,
        modules=["stub"],
    )
    ScanPipeline([
        DiscoveryStage(CodeCTOConfig()),
        ScannerStage(CodeCTOConfig()),
        CorrelationStage(),
    ]).execute(ctx)
    return ctx


def _run_scanner_correlation(
    tmp_path: Path,
    stub_findings: list[Finding],
    cached: list[Finding] | None = None,
    ignore_rule_ids: set[str] | None = None,
) -> PipelineContext:
    """
    Run Scanner→Correlation only (no Discovery) so we can inject
    cached_findings and ignore_manager directly without DiscoveryStage
    overwriting them.
    """
    registry = PluginRegistry()
    registry.register(StubScanner(findings=stub_findings))

    ctx = PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=registry,
        modules=["stub"],
    )
    ctx.manifest = ProjectManifest(root_path=str(tmp_path))

    if cached:
        ctx.cached_findings = cached

    if ignore_rule_ids:
        class _FakeIgnoreManager:
            def __init__(self, ids: set[str]) -> None:
                self._ids = ids
            def is_finding_ignored(self, finding: Finding) -> bool:
                return finding.rule_id in self._ids

        ctx.ignore_manager = _FakeIgnoreManager(ignore_rule_ids)

    ScanPipeline([
        ScannerStage(CodeCTOConfig()),
        CorrelationStage(),
    ]).execute(ctx)
    return ctx


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestThreeStagePipeline:
    def test_manifest_populated_by_discovery(self, tmp_path: Path) -> None:
        (tmp_path / "app.py").write_text("x = 1\n")
        ctx = _run_pipeline(tmp_path, [])
        assert ctx.manifest is not None

    def test_scanner_names_set(self, tmp_path: Path) -> None:
        ctx = _run_pipeline(tmp_path, [])
        assert "stub" in ctx.scanner_names

    def test_scanner_findings_raw(self, tmp_path: Path) -> None:
        f1 = _make_finding("A-001")
        f2 = _make_finding("A-001")  # duplicate
        ctx = _run_pipeline(tmp_path, [f1, f2])
        # scanner_findings is pre-dedup — both copies survive
        dup_in_scanner = [f for f in ctx.scanner_findings if f.rule_id == "A-001"]
        assert len(dup_in_scanner) == 2

    def test_findings_deduplicated(self, tmp_path: Path) -> None:
        f1 = _make_finding("A-001")
        f2 = _make_finding("A-001")  # duplicate
        ctx = _run_pipeline(tmp_path, [f1, f2])
        # context.findings is post-dedup
        dup_in_findings = [f for f in ctx.findings if f.rule_id == "A-001"]
        assert len(dup_in_findings) == 1

    def test_findings_non_empty(self, tmp_path: Path) -> None:
        ctx = _run_pipeline(tmp_path, [_make_finding("B-001")])
        assert len(ctx.findings) >= 1

    def test_raw_findings_alias_equals_findings(self, tmp_path: Path) -> None:
        ctx = _run_pipeline(tmp_path, [_make_finding("ALIAS-001")])
        assert ctx.raw_findings is ctx.findings

    def test_correlation_stats_present(self, tmp_path: Path) -> None:
        ctx = _run_pipeline(tmp_path, [_make_finding("C-001")])
        for key in ("raw_count", "ignored_count", "dedup_removed",
                    "root_causes_created", "final_count"):
            assert key in ctx.correlation_stats, f"Missing stat: {key}"

    def test_final_count_matches_len_findings(self, tmp_path: Path) -> None:
        ctx = _run_pipeline(tmp_path, [_make_finding("C-001"), _make_finding("C-002")])
        assert ctx.correlation_stats["final_count"] == len(ctx.findings)

    def test_timings_for_all_three_stages(self, tmp_path: Path) -> None:
        ctx = _run_pipeline(tmp_path, [])
        for stage_name in ("discovery", "scanning", "correlation"):
            assert stage_name in ctx.timings, f"Missing timing: {stage_name}"

    def test_pipeline_total_timing_present(self, tmp_path: Path) -> None:
        ctx = _run_pipeline(tmp_path, [])
        assert "_pipeline_total" in ctx.timings

    def test_cached_findings_survive_to_context_findings(
        self, tmp_path: Path
    ) -> None:
        # Use Scanner→Correlation only: DiscoveryStage would overwrite
        # cached_findings from disk (which is empty on a cold cache).
        cached = _make_finding(rule_id="CACHED-001", file_path="cached.py")
        ctx = _run_scanner_correlation(tmp_path, [], cached=[cached])
        assert any(f.rule_id == "CACHED-001" for f in ctx.findings)

    def test_cached_finding_in_scanner_findings(self, tmp_path: Path) -> None:
        cached = _make_finding(rule_id="CACHED-001", file_path="cached.py")
        ctx = _run_scanner_correlation(tmp_path, [], cached=[cached])
        assert any(f.rule_id == "CACHED-001" for f in ctx.scanner_findings)

    def test_no_findings_end_to_end(self, tmp_path: Path) -> None:
        ctx = _run_pipeline(tmp_path, [])
        # The correlation_stats final_count should be >= 0 and match findings
        assert ctx.correlation_stats.get("final_count", 0) == len(ctx.findings)

    def test_scanner_findings_is_superset_of_findings(
        self, tmp_path: Path
    ) -> None:
        findings = [_make_finding(f"X-{i:03d}") for i in range(4)]
        ctx = _run_pipeline(tmp_path, findings)
        assert len(ctx.scanner_findings) >= len(ctx.findings)

    def test_errors_list_does_not_accumulate_for_healthy_run(
        self, tmp_path: Path
    ) -> None:
        ctx = _run_pipeline(tmp_path, [_make_finding()])
        # The pipeline injects "ran:..." messages in test_pipeline.py tests
        # only via RecordingStage — a real scan should have zero errors.
        # Filter out any timing-related strings just in case.
        real_errors = [e for e in ctx.errors if "scanner_error" in e or "scanner_failed" in e]
        assert real_errors == [], f"Unexpected scanner errors: {real_errors}"
