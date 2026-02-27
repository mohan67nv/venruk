"""GA-5B GREEN tests — PatternCategory, PatternSeverity, PatternEvidence, extended models."""
from __future__ import annotations
import dataclasses
import pytest
from venruk.intelligence.repository.models import (
    PatternCategory, PatternSeverity, PatternEvidence,
    RepositoryKnowledgeSnapshot, RepositoryMetrics,
)


class TestPatternCategory:
    def test_has_all_expected_values(self):
        expected = {"NAMING", "STRUCTURAL", "BEHAVIORAL", "ARCHITECTURAL", "DEPENDENCY"}
        for name in expected:
            assert hasattr(PatternCategory, name), f"Missing: {name}"

    def test_naming_value(self):
        assert PatternCategory.NAMING.value == "naming"

    def test_structural_value(self):
        assert PatternCategory.STRUCTURAL.value == "structural"

    def test_is_str_enum(self):
        assert isinstance(PatternCategory.NAMING, str)


class TestPatternSeverity:
    def test_has_critical(self):
        assert PatternSeverity.CRITICAL.value == "critical"

    def test_has_all_levels(self):
        for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"):
            assert hasattr(PatternSeverity, level)

    def test_is_str_enum(self):
        assert isinstance(PatternSeverity.HIGH, str)


class TestPatternEvidence:
    def _ev(self, **kw):
        defaults = dict(evidence_id="ev-1", evidence_type="duplicate_rule_id", value="rule.sql_injection")
        defaults.update(kw)
        return PatternEvidence(**defaults)

    def test_frozen(self):
        ev = self._ev()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ev.value = "changed"

    def test_defaults(self):
        ev = self._ev()
        assert ev.confidence == 1.0
        assert ev.file_path is None
        assert ev.finding_id is None
        assert ev.line_number is None
        assert ev.metadata == {}

    def test_confidence_validation(self):
        with pytest.raises(ValueError):
            self._ev(confidence=1.5)

    def test_with_file_path(self):
        ev = self._ev(file_path="src/auth.py", line_number=42)
        assert ev.file_path == "src/auth.py"
        assert ev.line_number == 42

    def test_importable_from_package(self):
        from venruk.intelligence.repository import PatternEvidence  # noqa
        assert PatternEvidence is not None


class TestExtendedRepositoryMetrics:
    def test_pattern_fields_default_to_zero(self):
        m = RepositoryMetrics()
        assert m.duplicate_candidates == 0
        assert m.utility_clusters == 0
        assert m.architectural_patterns == 0
        assert m.naming_consistency_score == 1.0

    def test_existing_fields_unchanged(self):
        m = RepositoryMetrics(
            total_observations=5,
            duplicate_candidates=2,
            naming_consistency_score=0.75,
        )
        assert m.total_observations == 5
        assert m.duplicate_candidates == 2
        assert m.naming_consistency_score == 0.75

    def test_frozen(self):
        m = RepositoryMetrics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            m.duplicate_candidates = 5

    def test_backward_compat_construction(self):
        # Old code that only passes existing fields must still work
        m = RepositoryMetrics(total_observations=3, peak_memory_bytes=1024)
        assert m.total_observations == 3
        assert m.duplicate_candidates == 0


class TestExtendedKnowledgeSnapshot:
    def test_executed_capability_ids_default(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        assert snap.executed_capability_ids == ()

    def test_executed_capability_versions_default(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        assert snap.executed_capability_versions == ()

    def test_with_executed_capabilities(self):
        snap = RepositoryKnowledgeSnapshot(
            scan_id="s1",
            executed_capability_ids=("capability.repository_pattern",),
            executed_capability_versions=("1.0.0",),
        )
        assert "capability.repository_pattern" in snap.executed_capability_ids
        assert "1.0.0" in snap.executed_capability_versions

    def test_backward_compat(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="old-scan")
        assert snap.is_reproducible() is True
        cf = snap.compliance_fields()
        assert cf["scan_id"] == "old-scan"

    def test_frozen(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            snap.scan_id = "changed"
