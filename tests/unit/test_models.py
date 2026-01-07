"""Tests for the core data models."""

from __future__ import annotations

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Grade,
    Location,
    ScanResult,
    Severity,
)


class TestSeverity:
    """Test Severity enum properties."""

    def test_weights(self) -> None:
        assert Severity.CRITICAL.weight == 15.0
        assert Severity.HIGH.weight == 8.0
        assert Severity.MEDIUM.weight == 3.0
        assert Severity.LOW.weight == 1.0
        assert Severity.INFO.weight == 0.0

    def test_emoji(self) -> None:
        assert Severity.CRITICAL.emoji == "🔴"

    def test_color(self) -> None:
        assert "red" in Severity.CRITICAL.color


class TestConfidenceLevel:
    """Test ConfidenceLevel factors."""

    def test_factors(self) -> None:
        assert ConfidenceLevel.HIGH.factor == 1.0
        assert ConfidenceLevel.MEDIUM.factor == 0.7
        assert ConfidenceLevel.LOW.factor == 0.4


class TestLocation:
    """Test Location data model."""

    def test_short_representation(self) -> None:
        loc = Location(file_path="src/app.py", start_line=42, end_line=42)
        assert loc.short == "src/app.py:42"


class TestFinding:
    """Test Finding data model."""

    def test_auto_fingerprint(self) -> None:
        finding = Finding(
            id="SEC-001",
            title="Test",
            description="Test finding",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="test.py", start_line=1, end_line=1),
            rule_id="test-rule",
            scanner="test",
        )
        assert finding.fingerprint is not None
        assert len(finding.fingerprint) == 16

    def test_frozen_location(self) -> None:
        loc = Location(file_path="test.py", start_line=1, end_line=1)
        # Location is frozen (immutable)
        with pytest.raises(AttributeError):
            loc.file_path = "other.py"  # type: ignore


class TestScanResult:
    """Test ScanResult aggregation."""

    def test_severity_counts(self, sample_findings: list[Finding]) -> None:
        result = ScanResult(findings=sample_findings)
        assert result.critical_count == 1
        assert result.high_count == 2
        assert result.medium_count == 2
        assert result.low_count == 1
        assert result.total_count == 6

    def test_has_critical(self, sample_findings: list[Finding]) -> None:
        result = ScanResult(findings=sample_findings)
        assert result.has_critical() is True

    def test_no_critical(self) -> None:
        result = ScanResult(findings=[])
        assert result.has_critical() is False

    def test_findings_by_severity(self, sample_findings: list[Finding]) -> None:
        result = ScanResult(findings=sample_findings)
        by_sev = result.findings_by_severity()
        assert len(by_sev[Severity.CRITICAL]) == 1
        assert len(by_sev[Severity.HIGH]) == 2

    def test_findings_by_category(self, sample_findings: list[Finding]) -> None:
        result = ScanResult(findings=sample_findings)
        by_cat = result.findings_by_category()
        assert FindingCategory.SECRET in by_cat
        assert FindingCategory.SECURITY in by_cat

    def test_to_dict(self, sample_findings: list[Finding]) -> None:
        result = ScanResult(
            project_name="test-project",
            findings=sample_findings,
        )
        d = result.to_dict()
        assert d["project_name"] == "test-project"
        assert d["summary"]["total"] == 6
        assert len(d["findings"]) == 6
