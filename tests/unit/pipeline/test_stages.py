"""
Unit tests for DiscoveryStage, ScannerStage, and CorrelationStage.

DiscoveryStage tests verify:
  - manifest is populated after run()
  - ignore_manager is populated after run()
  - original_source_files are captured before cache pruning
  - scan_mode is upgraded to CHANGED when changed_only is set
  - cached_findings default to empty when cache is cold

ScannerStage tests verify (Phase 2 boundary):
  - scanner_names are resolved from modules / profile / defaults
  - scanner_findings is populated with raw scanner output + cached findings
  - NO deduplication happens in ScannerStage (moved to CorrelationStage)
  - NO correlation happens in ScannerStage (moved to CorrelationStage)
  - missing scanner names produce warnings, not crashes
  - plugin errors are appended to context.errors and do not abort the stage

CorrelationStage tests verify:
  - scanner_findings flows into context.findings via the stage
  - ignore filtering removes suppressed findings
  - deduplication removes fingerprint-identical findings
  - correlation groups findings and emits root-cause findings
  - correlation_stats diagnostic counters are correct
  - handles empty input gracefully
  - does not mutate context.scanner_findings
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ProjectManifest,
    ScanContext,
    ScanMode,
    Severity,
)
from codecto.pipeline.context import PipelineContext
from codecto.plugins.base import BaseScannerPlugin
from codecto.plugins.registry import PluginRegistry
from codecto.stages.correlation import CorrelationStage
from codecto.stages.discovery import DiscoveryStage
from codecto.stages.scanning import ScannerStage


# ── Shared helpers ─────────────────────────────────────────────────────────────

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
        scanner="test",
    )


def _make_context(
    tmp_path: Path,
    *,
    modules: list[str] | None = None,
    profile: str | None = None,
    scan_mode: ScanMode = ScanMode.QUICK,
    changed_only: bool = False,
    registry: PluginRegistry | None = None,
    manifest: ProjectManifest | None = None,
) -> PipelineContext:
    ctx = PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=registry or PluginRegistry(),
        modules=modules,
        profile=profile,
        scan_mode=scan_mode,
        changed_only=changed_only,
    )
    if manifest is not None:
        ctx.manifest = manifest
    return ctx


def _scanner_ctx_with_manifest(tmp_path: Path, registry: PluginRegistry | None = None, **kw) -> PipelineContext:
    """Return a context pre-populated with a ProjectManifest, ready for ScannerStage."""
    ctx = _make_context(tmp_path, registry=registry, **kw)
    ctx.manifest = ProjectManifest(root_path=str(tmp_path))
    return ctx


class StubScanner(BaseScannerPlugin):
    _name = "stub"
    _version = "0.1.0"
    _description = "Stub scanner for testing"
    _categories = ["security"]
    _supported_languages = ["*"]

    def __init__(self, findings: list[Finding] | None = None) -> None:
        super().__init__()
        self._findings = findings or []

    def scan(self, context: ScanContext) -> list[Finding]:
        return list(self._findings)


class ExplodingScanner(BaseScannerPlugin):
    _name = "boom"
    _version = "0.1.0"
    _description = "Always raises"
    _categories = ["security"]
    _supported_languages = ["*"]

    def scan(self, context: ScanContext) -> list[Finding]:
        raise RuntimeError("scanner exploded")


# ── DiscoveryStage tests ──────────────────────────────────────────────────────

class TestDiscoveryStage:
    def test_name_is_discovery(self) -> None:
        assert DiscoveryStage(CodeCTOConfig()).name == "discovery"

    def test_manifest_populated_after_run(self, tmp_path: Path) -> None:
        (tmp_path / "app.py").write_text("x = 1\n")
        ctx = _make_context(tmp_path)
        DiscoveryStage(CodeCTOConfig()).run(ctx)
        assert ctx.manifest is not None
        assert ctx.manifest.root_path == str(tmp_path)

    def test_ignore_manager_populated_after_run(self, tmp_path: Path) -> None:
        ctx = _make_context(tmp_path)
        DiscoveryStage(CodeCTOConfig()).run(ctx)
        assert ctx.ignore_manager is not None

    def test_original_source_files_captured(self, tmp_path: Path) -> None:
        (tmp_path / "main.py").write_text("pass\n")
        ctx = _make_context(tmp_path)
        DiscoveryStage(CodeCTOConfig()).run(ctx)
        assert isinstance(ctx.original_source_files, list)

    def test_cached_findings_default_empty_on_cold_cache(self, tmp_path: Path) -> None:
        ctx = _make_context(tmp_path)
        DiscoveryStage(CodeCTOConfig()).run(ctx)
        assert ctx.cached_findings == []

    def test_scan_mode_upgraded_to_changed_when_changed_only(
        self, tmp_path: Path
    ) -> None:
        ctx = _make_context(tmp_path, changed_only=True)
        with patch("codecto.stages.discovery.is_git_repo", return_value=False):
            DiscoveryStage(CodeCTOConfig()).run(ctx)
        assert ctx.scan_mode == ScanMode.CHANGED

    def test_returns_context(self, tmp_path: Path) -> None:
        ctx = _make_context(tmp_path)
        result = DiscoveryStage(CodeCTOConfig()).run(ctx)
        assert result is ctx

    def test_stage_name_in_pipeline_timings(self, tmp_path: Path) -> None:
        from codecto.pipeline.pipeline import ScanPipeline

        ctx = _make_context(tmp_path)
        ScanPipeline([DiscoveryStage(CodeCTOConfig())]).execute(ctx)
        assert "discovery" in ctx.timings


# ── ScannerStage tests (Phase 2 boundary) ────────────────────────────────────

class TestScannerStage:
    def test_name_is_scanning(self) -> None:
        assert ScannerStage(CodeCTOConfig()).name == "scanning"

    def test_returns_context(self, tmp_path: Path) -> None:
        registry = PluginRegistry()
        registry.register(StubScanner())
        ctx = _scanner_ctx_with_manifest(tmp_path, registry=registry, modules=["stub"])
        result = ScannerStage(CodeCTOConfig()).run(ctx)
        assert result is ctx

    def test_scanner_names_set_from_modules(self, tmp_path: Path) -> None:
        registry = PluginRegistry()
        registry.register(StubScanner())
        ctx = _scanner_ctx_with_manifest(tmp_path, registry=registry, modules=["stub"])
        ScannerStage(CodeCTOConfig()).run(ctx)
        assert ctx.scanner_names == ["stub"]

    def test_scanner_findings_populated(self, tmp_path: Path) -> None:
        f = _make_finding()
        registry = PluginRegistry()
        registry.register(StubScanner(findings=[f]))
        ctx = _scanner_ctx_with_manifest(tmp_path, registry=registry, modules=["stub"])
        ScannerStage(CodeCTOConfig()).run(ctx)
        assert any(r.rule_id == "TEST-001" for r in ctx.scanner_findings)

    def test_scanner_findings_not_deduplicated(self, tmp_path: Path) -> None:
        """ScannerStage must NOT deduplicate — that is CorrelationStage's job."""
        f1 = _make_finding(rule_id="DUP-001")
        f2 = _make_finding(rule_id="DUP-001")
        assert f1.fingerprint == f2.fingerprint

        registry = PluginRegistry()
        registry.register(StubScanner(findings=[f1, f2]))
        ctx = _scanner_ctx_with_manifest(tmp_path, registry=registry, modules=["stub"])
        ScannerStage(CodeCTOConfig()).run(ctx)

        # Both copies must survive into scanner_findings
        dup_findings = [r for r in ctx.scanner_findings if r.rule_id == "DUP-001"]
        assert len(dup_findings) == 2

    def test_cached_findings_merged_into_scanner_findings(
        self, tmp_path: Path
    ) -> None:
        cached = _make_finding(rule_id="CACHED-001", file_path="cached_file.py")
        registry = PluginRegistry()
        registry.register(StubScanner())
        ctx = _scanner_ctx_with_manifest(tmp_path, registry=registry, modules=["stub"])
        ctx.cached_findings = [cached]
        ScannerStage(CodeCTOConfig()).run(ctx)
        assert any(r.rule_id == "CACHED-001" for r in ctx.scanner_findings)

    def test_missing_scanner_does_not_crash(self, tmp_path: Path) -> None:
        ctx = _scanner_ctx_with_manifest(tmp_path, modules=["does-not-exist"])
        ScannerStage(CodeCTOConfig()).run(ctx)
        assert ctx.scanner_findings == []

    def test_exploding_scanner_appends_error_not_raise(
        self, tmp_path: Path
    ) -> None:
        registry = PluginRegistry()
        registry.register(ExplodingScanner())
        ctx = _scanner_ctx_with_manifest(tmp_path, registry=registry, modules=["boom"])
        ScannerStage(CodeCTOConfig()).run(ctx)
        assert any("boom" in e for e in ctx.errors)

    def test_default_modules_used_when_none_given(self, tmp_path: Path) -> None:
        from codecto.core.constants import QUICK_SCAN_MODULES

        ctx = _scanner_ctx_with_manifest(tmp_path)
        registry = PluginRegistry()
        for name in QUICK_SCAN_MODULES:
            class _S(BaseScannerPlugin):
                _name = name
                _version = "0.1.0"
                _description = ""
                _categories = ["security"]
                _supported_languages = ["*"]

                def scan(self, c: ScanContext) -> list[Finding]:
                    return []

            _S._name = name
            registry.register(_S())

        ctx.registry = registry
        ScannerStage(CodeCTOConfig()).run(ctx)
        assert set(ctx.scanner_names) == set(QUICK_SCAN_MODULES)

    def test_findings_field_not_written_by_scanner_stage(self, tmp_path: Path) -> None:
        """ScannerStage must not touch context.findings (CorrelationStage's field)."""
        f = _make_finding()
        registry = PluginRegistry()
        registry.register(StubScanner(findings=[f]))
        ctx = _scanner_ctx_with_manifest(tmp_path, registry=registry, modules=["stub"])
        ScannerStage(CodeCTOConfig()).run(ctx)
        assert ctx.findings == []  # still default — CorrelationStage not run yet


# ── CorrelationStage tests ────────────────────────────────────────────────────

class TestCorrelationStage:
    def test_name_is_correlation(self) -> None:
        assert CorrelationStage().name == "correlation"

    def test_returns_context(self, tmp_path: Path) -> None:
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [_make_finding()]
        result = CorrelationStage().run(ctx)
        assert result is ctx

    def test_scanner_findings_flow_to_findings(self, tmp_path: Path) -> None:
        f = _make_finding(rule_id="FLOW-001")
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [f]
        CorrelationStage().run(ctx)
        assert any(r.rule_id == "FLOW-001" for r in ctx.findings)

    def test_empty_scanner_findings_produces_empty_findings(
        self, tmp_path: Path
    ) -> None:
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = []
        CorrelationStage().run(ctx)
        assert ctx.findings == []

    def test_deduplication_removes_fingerprint_duplicates(
        self, tmp_path: Path
    ) -> None:
        f1 = _make_finding(rule_id="DUP-001")
        f2 = _make_finding(rule_id="DUP-001")
        assert f1.fingerprint == f2.fingerprint

        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [f1, f2]
        CorrelationStage().run(ctx)

        dup_findings = [r for r in ctx.findings if r.rule_id == "DUP-001"]
        assert len(dup_findings) == 1

    def test_dedup_keeps_first_occurrence(self, tmp_path: Path) -> None:
        f1 = _make_finding(rule_id="DUP-001")
        f2 = _make_finding(rule_id="DUP-001")
        f2.description = "second occurrence"

        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [f1, f2]
        CorrelationStage().run(ctx)

        surviving = [r for r in ctx.findings if r.rule_id == "DUP-001"]
        assert len(surviving) == 1
        assert surviving[0].description != "second occurrence"

    def test_ignore_filtering_via_ignore_manager(self, tmp_path: Path) -> None:
        """Findings that IgnoreManager marks as ignored are removed."""
        f_kept = _make_finding(rule_id="KEEP-001")
        f_ignored = _make_finding(rule_id="IGNORE-001")

        class _FakeIgnoreManager:
            def is_finding_ignored(self, finding: Finding) -> bool:
                return finding.rule_id == "IGNORE-001"

        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [f_kept, f_ignored]
        ctx.ignore_manager = _FakeIgnoreManager()
        CorrelationStage().run(ctx)

        rule_ids = {f.rule_id for f in ctx.findings}
        assert "KEEP-001" in rule_ids
        assert "IGNORE-001" not in rule_ids

    def test_no_ignore_manager_passes_all_findings(self, tmp_path: Path) -> None:
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [_make_finding("A"), _make_finding("B")]
        ctx.ignore_manager = None
        CorrelationStage().run(ctx)
        assert len(ctx.findings) == 2

    def test_scanner_findings_not_mutated(self, tmp_path: Path) -> None:
        """CorrelationStage must not alter context.scanner_findings."""
        f1 = _make_finding("DUP-001")
        f2 = _make_finding("DUP-001")
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [f1, f2]
        CorrelationStage().run(ctx)
        # scanner_findings should still contain both copies
        assert len(ctx.scanner_findings) == 2

    def test_correlation_stats_keys_present(self, tmp_path: Path) -> None:
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [_make_finding()]
        CorrelationStage().run(ctx)
        for key in ("raw_count", "ignored_count", "dedup_removed",
                    "root_causes_created", "final_count"):
            assert key in ctx.correlation_stats, f"Missing key: {key}"

    def test_correlation_stats_raw_count(self, tmp_path: Path) -> None:
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [_make_finding("A"), _make_finding("B")]
        CorrelationStage().run(ctx)
        assert ctx.correlation_stats["raw_count"] == 2

    def test_correlation_stats_ignored_count(self, tmp_path: Path) -> None:
        class _FakeIgnoreManager:
            def is_finding_ignored(self, finding: Finding) -> bool:
                return finding.rule_id == "IGN-001"

        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [_make_finding("KEEP-001"), _make_finding("IGN-001")]
        ctx.ignore_manager = _FakeIgnoreManager()
        CorrelationStage().run(ctx)
        assert ctx.correlation_stats["ignored_count"] == 1

    def test_correlation_stats_dedup_removed(self, tmp_path: Path) -> None:
        f1 = _make_finding("DUP-001")
        f2 = _make_finding("DUP-001")
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [f1, f2]
        CorrelationStage().run(ctx)
        assert ctx.correlation_stats["dedup_removed"] == 1

    def test_correlation_stats_final_count_matches_findings(
        self, tmp_path: Path
    ) -> None:
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = [_make_finding("A"), _make_finding("B")]
        CorrelationStage().run(ctx)
        assert ctx.correlation_stats["final_count"] == len(ctx.findings)

    def test_dependency_root_cause_created(self, tmp_path: Path) -> None:
        """Multiple findings for the same dependency should produce a root-cause."""
        dep_findings = [
            Finding(
                id=f"DEP-00{i}",
                title=f"Trivy: requests CVE-2024-{i:04d}",
                description="Dep vuln.",
                severity=Severity.HIGH,
                category=FindingCategory.DEPENDENCY,
                confidence=ConfidenceLevel.HIGH,
                location=Location(file_path="requirements.txt", start_line=1, end_line=1),
                rule_id=f"DEP-CVE-{i}",
                scanner="external-trivy",
            )
            for i in range(3)
        ]
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = dep_findings
        CorrelationStage().run(ctx)
        root_causes = [f for f in ctx.findings if f.is_root_cause]
        assert len(root_causes) >= 1

    def test_correlation_stats_root_causes_created(self, tmp_path: Path) -> None:
        dep_findings = [
            Finding(
                id=f"DEP-00{i}",
                title=f"Trivy: requests CVE-2024-{i:04d}",
                description="Dep vuln.",
                severity=Severity.HIGH,
                category=FindingCategory.DEPENDENCY,
                confidence=ConfidenceLevel.HIGH,
                location=Location(file_path="requirements.txt", start_line=1, end_line=1),
                rule_id=f"DEP-CVE-{i}",
                scanner="external-trivy",
            )
            for i in range(3)
        ]
        ctx = _make_context(tmp_path)
        ctx.scanner_findings = dep_findings
        CorrelationStage().run(ctx)
        assert ctx.correlation_stats["root_causes_created"] >= 1


# ── Regression tests: Scanner + Correlation together ─────────────────────────

class TestScannerCorrelationRegression:
    """
    Regression tests: running ScannerStage followed by CorrelationStage must
    produce the same net output as the old monolithic ScannerStage (before
    Phase 2 extraction).
    """

    def _run_both(
        self,
        tmp_path: Path,
        stub_findings: list[Finding],
        cached: list[Finding] | None = None,
    ) -> PipelineContext:
        registry = PluginRegistry()
        registry.register(StubScanner(findings=stub_findings))
        ctx = _scanner_ctx_with_manifest(tmp_path, registry=registry, modules=["stub"])
        if cached:
            ctx.cached_findings = cached
        ScannerStage(CodeCTOConfig()).run(ctx)
        CorrelationStage().run(ctx)
        return ctx

    def test_single_finding_reaches_context_findings(
        self, tmp_path: Path
    ) -> None:
        f = _make_finding("SINGLE-001")
        ctx = self._run_both(tmp_path, [f])
        assert any(r.rule_id == "SINGLE-001" for r in ctx.findings)

    def test_duplicates_removed_end_to_end(self, tmp_path: Path) -> None:
        f1 = _make_finding("DUP-001")
        f2 = _make_finding("DUP-001")
        ctx = self._run_both(tmp_path, [f1, f2])
        dups = [r for r in ctx.findings if r.rule_id == "DUP-001"]
        assert len(dups) == 1

    def test_cached_findings_survive_to_context_findings(
        self, tmp_path: Path
    ) -> None:
        cached = _make_finding(rule_id="CACHED-001", file_path="cached.py")
        ctx = self._run_both(tmp_path, [], cached=[cached])
        assert any(r.rule_id == "CACHED-001" for r in ctx.findings)

    def test_raw_findings_alias_points_to_findings(
        self, tmp_path: Path
    ) -> None:
        """backward-compat: context.raw_findings must return context.findings."""
        f = _make_finding("ALIAS-001")
        ctx = self._run_both(tmp_path, [f])
        assert ctx.raw_findings is ctx.findings

    def test_scanner_findings_is_superset_of_findings_when_no_dedup(
        self, tmp_path: Path
    ) -> None:
        """scanner_findings (pre-dedup) >= findings (post-dedup) by count."""
        findings = [_make_finding(f"X-{i:03d}") for i in range(5)]
        ctx = self._run_both(tmp_path, findings)
        assert len(ctx.scanner_findings) >= len(ctx.findings)
