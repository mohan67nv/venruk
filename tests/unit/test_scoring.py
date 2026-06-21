"""Tests for the scoring engine."""

from __future__ import annotations

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Grade,
    Location,
    Severity,
)
from codecto.scoring.engine import calculate_scores, score_to_grade


class TestScoreToGrade:
    """Test grade mapping from numeric scores."""

    def test_a_plus(self) -> None:
        assert score_to_grade(100.0) == Grade.A_PLUS
        assert score_to_grade(95.0) == Grade.A_PLUS

    def test_a(self) -> None:
        assert score_to_grade(94.9) == Grade.A
        assert score_to_grade(85.0) == Grade.A

    def test_b(self) -> None:
        assert score_to_grade(84.9) == Grade.B
        assert score_to_grade(75.0) == Grade.B

    def test_c(self) -> None:
        assert score_to_grade(74.9) == Grade.C
        assert score_to_grade(65.0) == Grade.C

    def test_d(self) -> None:
        assert score_to_grade(64.9) == Grade.D
        assert score_to_grade(50.0) == Grade.D

    def test_f(self) -> None:
        assert score_to_grade(49.9) == Grade.F
        assert score_to_grade(0.0) == Grade.F


class TestCalculateScores:
    """Test the scoring engine calculations."""

    def test_no_findings_gives_perfect_score(self) -> None:
        scores = calculate_scores([])
        assert scores.overall_score == 100.0
        assert scores.security_score == 100.0
        assert scores.quality_score == 100.0
        assert scores.grade == Grade.A_PLUS

    def test_critical_finding_lowers_security_score(self) -> None:
        findings = [
            Finding(
                id="SEC-001",
                title="Critical vuln",
                description="Test",
                severity=Severity.CRITICAL,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=Location(file_path="test.py", start_line=1, end_line=1),
                rule_id="test",
                scanner="test",
            ),
        ]
        scores = calculate_scores(findings)
        assert scores.security_score == 85.0  # 100 - 15*1.0
        assert scores.quality_score == 100.0  # Not affected

    def test_low_confidence_reduces_penalty(self) -> None:
        findings = [
            Finding(
                id="SEC-001",
                title="Low confidence vuln",
                description="Test",
                severity=Severity.CRITICAL,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.LOW,
                location=Location(file_path="test.py", start_line=1, end_line=1),
                rule_id="test",
                scanner="test",
            ),
        ]
        scores = calculate_scores(findings)
        # 100 - 15*0.4 = 94.0
        assert scores.security_score == 94.0

    def test_quality_findings_affect_maintainability(self) -> None:
        findings = [
            Finding(
                id="QUA-001",
                title="Complex function",
                description="Test",
                severity=Severity.MEDIUM,
                category=FindingCategory.QUALITY,
                confidence=ConfidenceLevel.HIGH,
                location=Location(file_path="test.py", start_line=1, end_line=1),
                rule_id="test",
                scanner="quality",
            ),
        ]
        scores = calculate_scores(findings)
        assert scores.quality_score < 100.0
        assert scores.maintainability_score < 100.0  # Quality affects this too

    def test_mixed_findings(self, sample_findings: list[Finding]) -> None:
        scores = calculate_scores(sample_findings)
        assert 0 <= scores.overall_score <= 100
        assert 0 <= scores.security_score <= 100
        assert 0 <= scores.quality_score <= 100
        assert scores.grade in list(Grade)

    def test_score_floor_at_zero(self) -> None:
        """Ensure scores can't go negative even with many critical findings."""
        findings = [
            Finding(
                id=f"SEC-{i:03d}",
                title=f"Critical #{i}",
                description="Test",
                severity=Severity.CRITICAL,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=Location(file_path="test.py", start_line=i, end_line=i),
                rule_id="test",
                scanner="test",
            )
            for i in range(20)
        ]
        scores = calculate_scores(findings)
        assert scores.security_score == 0.0  # Floored at 0
        assert scores.overall_score >= 0.0

    def test_scorecard_to_dict(self) -> None:
        scores = calculate_scores([])
        d = scores.to_dict()
        assert "security" in d
        assert "quality" in d
        assert "overall" in d
        assert "grade" in d
        assert d["grade"] == "A+"
