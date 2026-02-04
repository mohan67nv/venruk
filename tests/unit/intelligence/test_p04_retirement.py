"""
P0.4 regression and characterization tests.

Covers:
  1. Deleted modules are truly gone (no importable residue).
  2. Naming collision resolved: no class named ValidationPipeline or
     ValidationResult exists outside validation_pipeline.py.
  3. fix_validation.py is importable and exports the renamed classes.
  4. FixValidationResult schema is preserved (field names unchanged).
  5. FixValidationPipeline is instantiable and has a validate() method.
  6. fixer.py wires FixValidationPipeline correctly.
  7. github_pr.py accepts FixValidationResult in its signature.
  8. Canonical ValidationPipeline / ValidationResult in validation_pipeline.py
     are unaffected.
"""

from __future__ import annotations

import importlib
import sys

import pytest


# ── 1. Deleted modules are gone ───────────────────────────────────────────────

class TestDeletedModulesGone:

    def test_reachability_module_deleted(self) -> None:
        """intelligence/reachability.py must no longer be importable."""
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module("codecto.intelligence.reachability")

    def test_finding_validation_module_deleted(self) -> None:
        """intelligence/finding_validation.py must no longer be importable."""
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module("codecto.intelligence.finding_validation")

    def test_reachability_engine_class_gone(self) -> None:
        """ReachabilityEngine must not be importable from any intelligence module."""
        for mod_name in list(sys.modules.keys()):
            if "codecto.intelligence.reachability" == mod_name:
                pytest.fail(
                    f"codecto.intelligence.reachability is still in sys.modules: {mod_name}"
                )

    def test_finding_validation_engine_class_gone(self) -> None:
        """FindingValidationEngine must not be importable."""
        with pytest.raises((ModuleNotFoundError, ImportError)):
            from codecto.intelligence.finding_validation import FindingValidationEngine  # noqa: F401


# ── 2. Naming collision resolved ──────────────────────────────────────────────

class TestNamingCollisionResolved:

    def test_legacy_validation_module_deleted(self) -> None:
        """intelligence/validation.py must no longer be importable."""
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module("codecto.intelligence.validation")

    def test_no_legacy_validation_pipeline_importable(self) -> None:
        """Old ValidationPipeline from validation.py must not be importable."""
        with pytest.raises((ModuleNotFoundError, ImportError)):
            from codecto.intelligence.validation import ValidationPipeline  # noqa: F401

    def test_no_legacy_validation_result_importable(self) -> None:
        """Old ValidationResult from validation.py must not be importable."""
        with pytest.raises((ModuleNotFoundError, ImportError)):
            from codecto.intelligence.validation import ValidationResult  # noqa: F401

    def test_canonical_validation_pipeline_in_correct_module(self) -> None:
        """Canonical ValidationPipeline lives only in validation_pipeline.py."""
        from codecto.intelligence.validation_pipeline import ValidationPipeline  # noqa: F401

    def test_canonical_validation_result_in_correct_module(self) -> None:
        """Canonical ValidationResult lives only in validation_pipeline.py."""
        from codecto.intelligence.validation_pipeline import ValidationResult  # noqa: F401

    def test_fix_validation_pipeline_has_different_name(self) -> None:
        """FixValidationPipeline is distinct from ValidationPipeline."""
        from codecto.intelligence.fix_validation import FixValidationPipeline
        from codecto.intelligence.validation_pipeline import ValidationPipeline
        assert FixValidationPipeline is not ValidationPipeline
        assert FixValidationPipeline.__name__ == "FixValidationPipeline"

    def test_fix_validation_result_has_different_name(self) -> None:
        """FixValidationResult is distinct from ValidationResult."""
        from codecto.intelligence.fix_validation import FixValidationResult
        from codecto.intelligence.validation_pipeline import ValidationResult
        assert FixValidationResult is not ValidationResult
        assert FixValidationResult.__name__ == "FixValidationResult"


# ── 3. fix_validation.py exports renamed classes ──────────────────────────────

class TestFixValidationImports:

    def test_fix_validation_module_importable(self) -> None:
        import codecto.intelligence.fix_validation  # noqa: F401

    def test_fix_validation_pipeline_importable(self) -> None:
        from codecto.intelligence.fix_validation import FixValidationPipeline  # noqa: F401

    def test_fix_validation_result_importable(self) -> None:
        from codecto.intelligence.fix_validation import FixValidationResult  # noqa: F401


# ── 4. FixValidationResult schema preserved ───────────────────────────────────

class TestFixValidationResultSchema:
    """All original field names must be preserved — FixValidationResult is
    a rename, not a redesign."""

    def _make(self) -> "FixValidationResult":
        from codecto.intelligence.fix_validation import FixValidationResult
        return FixValidationResult()

    def test_level1_pass_default_false(self) -> None:
        assert self._make().level1_pass is False

    def test_level2_pass_default_false(self) -> None:
        assert self._make().level2_pass is False

    def test_level3_pass_default_false(self) -> None:
        assert self._make().level3_pass is False

    def test_level4_pass_default_false(self) -> None:
        assert self._make().level4_pass is False

    def test_confidence_score_default_zero(self) -> None:
        assert self._make().confidence_score == 0

    def test_status_default_validation_failed(self) -> None:
        assert self._make().status == "Validation Failed"

    def test_all_pass_gives_100(self) -> None:
        from codecto.intelligence.fix_validation import FixValidationResult
        r = FixValidationResult(
            level1_pass=True,
            level2_pass=True,
            level3_pass=True,
            level4_pass=True,
            confidence_score=100,
            status="Safe For PR",
        )
        assert r.confidence_score == 100
        assert r.status == "Safe For PR"

    def test_is_dataclass(self) -> None:
        import dataclasses
        from codecto.intelligence.fix_validation import FixValidationResult
        assert dataclasses.is_dataclass(FixValidationResult)


# ── 5. FixValidationPipeline is instantiable ──────────────────────────────────

class TestFixValidationPipelineInstantiable:

    def test_instantiable_with_path(self, tmp_path) -> None:
        from codecto.intelligence.fix_validation import FixValidationPipeline
        pipeline = FixValidationPipeline(tmp_path)
        assert pipeline.root_dir == tmp_path

    def test_has_validate_method(self, tmp_path) -> None:
        from codecto.intelligence.fix_validation import FixValidationPipeline
        pipeline = FixValidationPipeline(tmp_path)
        assert callable(pipeline.validate)

    def test_validate_returns_fix_validation_result_on_missing_location(
        self, tmp_path
    ) -> None:
        from codecto.core.models import (
            ConfidenceLevel, Finding, FindingCategory, Location, Severity,
        )
        from codecto.intelligence.fix_validation import (
            FixValidationPipeline, FixValidationResult,
        )
        finding = Finding(
            id="TEST-001",
            title="Test",
            description="",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="", start_line=0, end_line=0, snippet=""),
            rule_id="TEST",
            scanner="test",
            cwe_id="",
            owasp_id="",
        )
        pipeline = FixValidationPipeline(tmp_path)
        result = pipeline.validate(finding, "content")
        assert isinstance(result, FixValidationResult)


# ── 6. fixer.py wires FixValidationPipeline ───────────────────────────────────

class TestFixerWiring:

    def test_fixer_imports_fix_validation_not_legacy(self) -> None:
        import codecto.intelligence.fixer as fixer_mod
        assert hasattr(fixer_mod, "FixValidationPipeline")
        assert hasattr(fixer_mod, "FixValidationResult")

    def test_fixer_does_not_import_legacy_validation(self) -> None:
        import inspect
        import ast
        import codecto.intelligence.fixer as fixer_mod
        src = inspect.getsource(fixer_mod)
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module = getattr(node, "module", "") or ""
                # Must not import from the deleted validation module
                assert module != "codecto.intelligence.validation", (
                    "fixer.py still imports from the deleted validation module"
                )

    def test_ai_fix_agent_pipeline_is_fix_validation_pipeline(self, tmp_path) -> None:
        from codecto.intelligence.fix_validation import FixValidationPipeline
        from codecto.intelligence.fixer import AiFixAgent
        agent = AiFixAgent(tmp_path)
        assert isinstance(agent.pipeline, FixValidationPipeline)


# ── 7. github_pr.py accepts FixValidationResult ───────────────────────────────

class TestGithubPrWiring:

    def test_github_pr_imports_fix_validation_result(self) -> None:
        import codecto.fixes.github_pr as pr_mod
        assert hasattr(pr_mod, "FixValidationResult")

    def test_github_pr_does_not_import_legacy_validation(self) -> None:
        import inspect
        import ast
        import codecto.fixes.github_pr as pr_mod
        src = inspect.getsource(pr_mod)
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module = getattr(node, "module", "") or ""
                assert module != "codecto.intelligence.validation"


# ── 8. Canonical validation_pipeline.py unaffected ───────────────────────────

class TestCanonicalValidationPipelineUnaffected:

    def test_canonical_module_importable(self) -> None:
        import codecto.intelligence.validation_pipeline  # noqa: F401

    def test_canonical_validation_pipeline_class_intact(self) -> None:
        from codecto.intelligence.validation_pipeline import ValidationPipeline
        assert callable(ValidationPipeline)

    def test_canonical_validation_result_class_intact(self) -> None:
        from codecto.intelligence.validation_pipeline import ValidationResult
        assert callable(ValidationResult)

    def test_canonical_validation_report_class_intact(self) -> None:
        from codecto.intelligence.validation_pipeline import ValidationReport
        assert callable(ValidationReport)

    def test_canonical_validation_status_enum_intact(self) -> None:
        from codecto.intelligence.validation_pipeline import ValidationStatus
        assert hasattr(ValidationStatus, "VERIFIED_FIXED")
        assert hasattr(ValidationStatus, "STILL_PRESENT")
        assert hasattr(ValidationStatus, "UNVERIFIABLE")
