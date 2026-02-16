"""
S4 — Silent Exception Handling Hardening — characterization tests.

TDD: written BEFORE implementation.

Audit classification
--------------------
The codebase contains ~60 broad-except sites.  After classification, all
fall into one of three categories:

  ALREADY COVERED (P1.4/P1.4a):
    stages/enrichment.py:85  – swallowed exc  → status="failed" in diagnostics
    stages/risk.py:87        – swallowed exc  → status="failed" in diagnostics
    ⟹ No new work required.

  ACCEPTABLE RECOVERY (intentional, zero observability gap):
    pipeline/pipeline.py:76  – re-raises after recording status="failed"
    plugins/loader.py:64     – logs WARNING per plugin; fallback to builtins
    plugins/loader.py:155    – logs DEBUG per builtin; graceful skip
    intelligence/ownership.py:103  – logs DEBUG for CODEOWNERS parse error
    intelligence/ownership.py:154  – yaml.safe_load failure; None ≡ "no owner"
    intelligence/ownership.py:188  – git subprocess errors; None ≡ "no owner"
    intelligence/ownership.py:221  – git subprocess errors; None ≡ "no owner"
    stages/scanning.py:138   – future.result() exc already logged + appended
    stages/scanning.py:175   – scanner exc logged + appended to errors
    core/cache.py:40         – cache load failure → logs WARNING + empty cache
    core/cache.py:112        – corrupt cached finding → logs DEBUG + skips entry
    intelligence/ast_builder.py:100/113  – file parse failure → logs WARNING
    intelligence/ast_builder.py:399      – ast.unparse fallback; harmless
    scanners/*/scanner.py    – per-file scanner errors; logs + returns []
    ⟹ Already observable via logging. No change required.

  OBSERVABILITY GAPS (real gaps this task must fix):
    Gap 1 — stages/scanning.py:89
      ``_ensure_plugins_loaded`` silently swallows ``load_plugins()`` failure
      with bare ``except Exception: pass``.  No log, no context.errors entry.
      The outer ``if context.registry.count == 0`` guard guarantees the fallback
      to ``load_builtin_plugins`` runs, so scan doesn't abort, but the
      entrypoint-plugin failure is completely invisible.

    Gap 2 — core/cache.py:76  (CacheManager.save)
      ``save()`` wraps its body in ``except Exception as e`` and calls
      ``logger.warning()``.  This IS observable via logging.  However it is
      not appended to any structured output.  Because cache save is outside
      the pipeline context boundary, it cannot use context.errors.  The
      existing ``logger.warning`` is the correct and sufficient mechanism.
      ⟹ Classified ACCEPTABLE — already observable via logging.

  FINAL SCOPE OF S4 WORK:
    Fix 1 — stages/scanning.py:89: add logger.warning call before passing.
    No context.errors addition needed (PipelineContext not in scope at that
    call site without threading through context — and load_plugins is
    deliberately fire-and-forget with builtin fallback).

Tests in this file (12 total)
------------------------------
Group 1: Audit verification — existing coverage confirmed      (4 tests)
Group 2: Gap 1 — plugin load failure logging                   (4 tests)
Group 3: Non-regression — all existing behaviors unchanged     (4 tests)
"""

from __future__ import annotations

import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from codecto.pipeline.context import PipelineContext
from codecto.plugins.registry import PluginRegistry
from codecto.stages.scanning import ScannerStage
from codecto.core.config import CodeCTOConfig


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_empty_config() -> CodeCTOConfig:
    return CodeCTOConfig()


def _make_context(root: Path | None = None, registry: PluginRegistry | None = None) -> PipelineContext:
    ctx = PipelineContext(
        root_path=root or Path("/tmp/fake"),
        config=_make_empty_config(),
        registry=registry if registry is not None else PluginRegistry(),
    )
    return ctx


def _make_stage() -> ScannerStage:
    return ScannerStage(_make_empty_config())


# ──────────────────────────────────────────────────────────────────────────────
# Group 1: Audit verification — existing P1.4/P1.4a coverage confirmed
# ──────────────────────────────────────────────────────────────────────────────

class TestExistingCoverageVerification:
    """
    Verify that P1.4a already covers RiskStage and EnrichmentStage swallow paths.
    These tests document the existing state; they must stay GREEN before and after.
    """

    def test_enrichment_stage_sets_failed_status_on_swallowed_exception(self) -> None:
        """EnrichmentStage records status='failed' when _run_enrichment raises."""
        from codecto.stages.enrichment import EnrichmentStage
        from codecto.core.models import Finding, Severity, FindingCategory, Location, ConfidenceLevel

        ctx = _make_context()
        ctx.findings = [
            Finding(
                id="f1",
                title="T",
                description="D",
                severity=Severity.HIGH,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=Location(file_path="a.py", start_line=1, end_line=1),
                rule_id="TEST-001",
                scanner="test",
            )
        ]

        with patch(
            "codecto.stages.enrichment.EnrichmentStage._run_enrichment",
            side_effect=RuntimeError("boom"),
        ):
            EnrichmentStage().run(ctx)

        assert ctx.stage_diagnostics.get("enrichment", {}).get("status") == "failed"
        assert any("EnrichmentStage" in e for e in ctx.errors)

    def test_risk_stage_sets_failed_status_on_swallowed_exception(self) -> None:
        """RiskStage records status='failed' when _run_analysis raises."""
        from codecto.stages.risk import RiskStage
        from unittest.mock import MagicMock

        ctx = _make_context()
        ctx.graph = MagicMock()  # non-None so skipped guard doesn't fire

        with patch(
            "codecto.stages.risk.RiskStage._run_analysis",
            side_effect=RuntimeError("analysis boom"),
        ):
            RiskStage().run(ctx)

        assert ctx.stage_diagnostics.get("risk", {}).get("status") == "failed"
        assert any("RiskStage" in e for e in ctx.errors)

    def test_enrichment_stage_sets_skipped_status_on_no_findings(self) -> None:
        """EnrichmentStage records status='skipped' when findings list is empty."""
        from codecto.stages.enrichment import EnrichmentStage

        ctx = _make_context()
        ctx.findings = []
        EnrichmentStage().run(ctx)
        assert ctx.stage_diagnostics.get("enrichment", {}).get("status") == "skipped"

    def test_risk_stage_sets_skipped_status_on_no_graph(self) -> None:
        """RiskStage records status='skipped' when context.graph is None."""
        from codecto.stages.risk import RiskStage

        ctx = _make_context()
        ctx.graph = None
        RiskStage().run(ctx)
        assert ctx.stage_diagnostics.get("risk", {}).get("status") == "skipped"


# ──────────────────────────────────────────────────────────────────────────────
# Group 2: Gap 1 — plugin load failure must be logged
# ──────────────────────────────────────────────────────────────────────────────

class TestPluginLoadFailureLogging:
    """
    S4 Gap 1: _ensure_plugins_loaded() silently swallows load_plugins() failure.

    Current code (scanning.py:87-90):
        try:
            load_plugins(context.registry)
        except Exception:
            pass   ← no log, no context.errors

    After fix: the except block must call logger.warning() before pass.
    The builtin fallback behavior must remain unchanged.
    """

    def test_load_plugins_failure_emits_warning_log(self) -> None:
        """
        When load_plugins() raises, ScannerStage must emit a WARNING log.

        RED: currently no log is emitted — exception is silently swallowed.

        We patch the module-level logger directly to assert the warning call
        independent of structlog's global renderer configuration.
        """
        stage = _make_stage()
        registry = PluginRegistry()
        ctx = _make_context(registry=registry)

        with (
            patch("codecto.stages.scanning.load_plugins", side_effect=RuntimeError("ep broken")),
            patch("codecto.stages.scanning.load_builtin_plugins") as mock_builtins,
            patch.object(stage, "_resolve_modules", return_value=[]),
            patch.object(stage, "_execute_scanners", return_value=[]),
            patch("codecto.stages.scanning.logger") as mock_logger,
        ):
            mock_builtins.return_value = registry
            stage.run(ctx)

        # logger.warning(...) must have been called at least once
        assert mock_logger.warning.called, (
            "S4 Gap 1: load_plugins() failure produced no WARNING log. "
            "Add logger.warning(...) in the except block of _ensure_plugins_loaded()."
        )

    def test_load_plugins_failure_warning_contains_error_info(self) -> None:
        """
        The warning log must reference the error so operators can diagnose it.

        RED: no log exists at all, so no error info can be present.
        """
        stage = _make_stage()
        registry = PluginRegistry()
        ctx = _make_context(registry=registry)

        error_msg = "entry_point_load_exploded_uniquely_xyz"

        with (
            patch("codecto.stages.scanning.load_plugins", side_effect=RuntimeError(error_msg)),
            patch("codecto.stages.scanning.load_builtin_plugins", return_value=registry),
            patch.object(stage, "_resolve_modules", return_value=[]),
            patch.object(stage, "_execute_scanners", return_value=[]),
            patch("codecto.stages.scanning.logger") as mock_logger,
        ):
            stage.run(ctx)

        # Check that the error string was passed to the warning call
        warning_calls = mock_logger.warning.call_args_list
        all_call_repr = str(warning_calls)
        assert error_msg in all_call_repr, (
            f"S4 Gap 1: warning log does not include the error message '{error_msg}'. "
            f"Warning calls: {all_call_repr}"
        )

    def test_builtin_fallback_still_runs_after_load_plugins_failure(self) -> None:
        """
        The builtin fallback must still execute after load_plugins() raises.
        This verifies non-regression of the recovery behavior.
        """
        stage = _make_stage()
        registry = PluginRegistry()
        ctx = _make_context(registry=registry)

        with (
            patch("codecto.stages.scanning.load_plugins", side_effect=RuntimeError("ep broken")),
            patch("codecto.stages.scanning.load_builtin_plugins") as mock_builtins,
            patch.object(stage, "_resolve_modules", return_value=[]),
            patch.object(stage, "_execute_scanners", return_value=[]),
        ):
            mock_builtins.return_value = registry
            stage.run(ctx)

        mock_builtins.assert_called_once()

    def test_load_plugins_success_does_not_emit_extra_warning(self) -> None:
        """
        When load_plugins() succeeds, no plugin-load-failure warning is emitted.
        Ensures the warning is conditional on failure only.
        """
        stage = _make_stage()
        registry = PluginRegistry()
        fake_plugin = MagicMock()
        fake_plugin.name = "mock_scanner"

        ctx = _make_context(registry=registry)

        def _succeed(reg: PluginRegistry) -> PluginRegistry:
            reg._plugins["mock_scanner"] = fake_plugin
            return reg

        with (
            patch("codecto.stages.scanning.load_plugins", side_effect=_succeed),
            patch.object(stage, "_resolve_modules", return_value=[]),
            patch.object(stage, "_execute_scanners", return_value=[]),
            patch("codecto.stages.scanning.logger") as mock_logger,
        ):
            stage.run(ctx)

        # logger.warning must NOT have been called (no failure occurred)
        assert not mock_logger.warning.called, (
            "No warning should be emitted when load_plugins() succeeds. "
            f"Unexpected warning calls: {mock_logger.warning.call_args_list}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 3: Non-regression — existing behaviors unchanged
# ──────────────────────────────────────────────────────────────────────────────

class TestNonRegression:
    """
    Verify that the S4 fix does not change any existing observable behavior.
    """

    def test_plugin_load_failure_does_not_raise(self) -> None:
        """
        _ensure_plugins_loaded() must never raise even after the fix.
        The scan must proceed via the builtin fallback.
        """
        stage = _make_stage()
        registry = PluginRegistry()
        ctx = _make_context(registry=registry)

        with (
            patch("codecto.stages.scanning.load_plugins", side_effect=RuntimeError("boom")),
            patch("codecto.stages.scanning.load_builtin_plugins", return_value=registry),
            patch.object(stage, "_resolve_modules", return_value=[]),
            patch.object(stage, "_execute_scanners", return_value=[]),
        ):
            # Must not raise
            stage.run(ctx)

    def test_scanner_error_appended_to_context_errors(self) -> None:
        """
        A scanner crash during _run_single_scanner already appends to
        context.errors and logs. This behavior must remain unchanged.
        """
        stage = _make_stage()
        registry = PluginRegistry()
        ctx = _make_context(registry=registry)

        # Simulate a working plugin that crashes during scan
        fake_plugin = MagicMock()
        fake_plugin.scan.side_effect = RuntimeError("scanner crash")
        fake_plugin.configure = MagicMock()
        registry._plugins["crash_scanner"] = fake_plugin

        from codecto.core.models import ScanContext, ProjectManifest

        scan_ctx = ScanContext(
            manifest=ProjectManifest(root_path="/tmp", source_files=[]),
            config={},
            changed_files=[],
            scan_mode=None,
        )
        findings = stage._run_single_scanner("crash_scanner", scan_ctx, ctx)

        assert findings == []
        assert any("crash_scanner" in e for e in ctx.errors)

    def test_load_plugins_not_called_when_registry_already_populated(self) -> None:
        """
        If the registry already has plugins, _ensure_plugins_loaded() must
        not call load_plugins() at all — no change from current behavior.
        """
        stage = _make_stage()
        registry = PluginRegistry()
        fake_plugin = MagicMock()
        fake_plugin.name = "existing_plugin"
        registry._plugins["existing_plugin"] = fake_plugin

        ctx = _make_context(registry=registry)

        with (
            patch("codecto.stages.scanning.load_plugins") as mock_load,
            patch("codecto.stages.scanning.load_builtin_plugins") as mock_builtins,
            patch.object(stage, "_resolve_modules", return_value=[]),
            patch.object(stage, "_execute_scanners", return_value=[]),
        ):
            stage.run(ctx)

        mock_load.assert_not_called()
        mock_builtins.assert_not_called()

    def test_enrichment_and_risk_stage_existing_coverage_unchanged(self) -> None:
        """
        P1.4a coverage of EnrichmentStage and RiskStage must not regress.
        Stage diagnostics must still be correctly populated.
        """
        from codecto.stages.enrichment import EnrichmentStage
        from codecto.stages.risk import RiskStage

        # EnrichmentStage empty-findings → skipped
        ctx1 = _make_context()
        ctx1.findings = []
        EnrichmentStage().run(ctx1)
        assert ctx1.stage_diagnostics["enrichment"]["status"] == "skipped"

        # RiskStage no-graph → skipped
        ctx2 = _make_context()
        ctx2.graph = None
        RiskStage().run(ctx2)
        assert ctx2.stage_diagnostics["risk"]["status"] == "skipped"
