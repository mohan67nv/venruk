from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Grade,
    Location,
    Severity,
)
from codecto.scoring.engine import _clamp, calculate_scores, score_to_grade


def test_clamp():
    assert _clamp(105.0) == 100.0
    assert _clamp(-5.0) == 0.0
    assert _clamp(50.0) == 50.0


def test_score_to_grade():
    assert score_to_grade(96.0) == Grade.A_PLUS
    assert score_to_grade(85.0) == Grade.A
    assert score_to_grade(75.0) == Grade.B
    assert score_to_grade(65.0) == Grade.C
    assert score_to_grade(50.0) == Grade.D
    assert score_to_grade(49.9) == Grade.F
    assert score_to_grade(0.0) == Grade.F


def test_calculate_scores_no_findings():
    score_card = calculate_scores([])
    assert score_card.overall_score == 100.0
    assert score_card.security_score == 100.0
    assert score_card.grade == Grade.A_PLUS


def test_calculate_scores_with_critical_security():
    finding = Finding(
        id="SEC-001",
        title="Critical Vulnerability",
        description="A massive bug.",
        severity=Severity.CRITICAL,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="test.py", start_line=1, end_line=1),
        rule_id="RULE-1",
        scanner="test_scanner",
    )
    
    score_card = calculate_scores([finding])
    
    # Severity.CRITICAL weight is 15.0, Confidence HIGH factor is 1.0
    # penalty = 15.0 * 1.0 = 15.0
    # Security score should drop to 85.0
    assert score_card.security_score == 85.0
    
    # Quality and Maintainability shouldn't be affected by SECURITY finding
    assert score_card.quality_score == 100.0
    assert score_card.maintainability_score == 100.0


def test_calculate_scores_quality_impacts_maintainability():
    finding = Finding(
        id="QUAL-001",
        title="Bad Quality",
        description="Spaghetti code.",
        severity=Severity.HIGH,
        category=FindingCategory.QUALITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="test.py", start_line=1, end_line=1),
        rule_id="RULE-1",
        scanner="test_scanner",
    )
    
    score_card = calculate_scores([finding])
    
    # Severity.HIGH = 8.0 penalty
    assert score_card.quality_score == 92.0
    # Maintainability takes 50% penalty = 4.0
    assert score_card.maintainability_score == 96.0
