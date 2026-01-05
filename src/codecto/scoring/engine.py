"""
Scoring engine — calculates weighted multi-dimensional scores.

Produces Security, Quality, Maintainability, Architecture, Compliance,
and Overall CTO Score (0–100) with letter grades from A+ to F.
"""

from __future__ import annotations

from codecto.core.constants import SCORE_WEIGHTS
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Grade,
    ScoreCard,
    Severity,
)
from codecto.utils.logger import get_logger

logger = get_logger(__name__)

# ─── Grade Thresholds ─────────────────────────────────────────────────────────

GRADE_THRESHOLDS: list[tuple[float, Grade]] = [
    (95.0, Grade.A_PLUS),
    (85.0, Grade.A),
    (75.0, Grade.B),
    (65.0, Grade.C),
    (50.0, Grade.D),
    (0.0, Grade.F),
]

# ─── Category → Score Dimension Mapping ───────────────────────────────────────

CATEGORY_TO_DIMENSION: dict[FindingCategory, str] = {
    FindingCategory.SECURITY: "security",
    FindingCategory.SECRET: "security",
    FindingCategory.QUALITY: "quality",
    FindingCategory.DEPENDENCY: "security",
    FindingCategory.ARCHITECTURE: "architecture",
    FindingCategory.CONFIGURATION: "security",
    FindingCategory.PERFORMANCE: "quality",
    FindingCategory.COMPLIANCE: "compliance",
    FindingCategory.DOCKER: "security",
    FindingCategory.KUBERNETES: "security",
    FindingCategory.IAC: "security",
    FindingCategory.SUPPLY_CHAIN: "security",
}


def calculate_scores(findings: list[Finding]) -> ScoreCard:
    """
    Calculate multi-dimensional scores from a list of findings.

    Scoring Formula:
        dimension_score = 100 - Σ(severity_weight × confidence_factor)
        clamped to [0, 100]

    Overall CTO Score:
        weighted_average(
            security × 0.30,
            quality × 0.25,
            maintainability × 0.20,
            architecture × 0.15,
            compliance × 0.10,
        )

    Args:
        findings: All findings from the scan.

    Returns:
        A ScoreCard with all dimension scores and an overall grade.
    """
    # Accumulate penalty points per dimension
    penalties: dict[str, float] = {
        "security": 0.0,
        "quality": 0.0,
        "maintainability": 0.0,
        "architecture": 0.0,
        "compliance": 0.0,
    }

    for finding in findings:
        dimension = CATEGORY_TO_DIMENSION.get(finding.category, "quality")
        penalty = finding.severity.weight * finding.confidence.factor
        penalties[dimension] += penalty

        # Quality findings also affect maintainability
        if finding.category == FindingCategory.QUALITY:
            penalties["maintainability"] += penalty * 0.5

    # Calculate dimension scores (100 - penalties, clamped to [0, 100])
    security_score = _clamp(100.0 - penalties["security"])
    quality_score = _clamp(100.0 - penalties["quality"])
    maintainability_score = _clamp(100.0 - penalties["maintainability"])
    architecture_score = _clamp(100.0 - penalties["architecture"])
    compliance_score = _clamp(100.0 - penalties["compliance"])

    # Calculate weighted overall CTO Score
    overall_score = _clamp(
        security_score * SCORE_WEIGHTS["security"]
        + quality_score * SCORE_WEIGHTS["quality"]
        + maintainability_score * SCORE_WEIGHTS["maintainability"]
        + architecture_score * SCORE_WEIGHTS["architecture"]
        + compliance_score * SCORE_WEIGHTS["compliance"]
    )

    grade = score_to_grade(overall_score)

    score_card = ScoreCard(
        security_score=round(security_score, 1),
        quality_score=round(quality_score, 1),
        maintainability_score=round(maintainability_score, 1),
        architecture_score=round(architecture_score, 1),
        compliance_score=round(compliance_score, 1),
        overall_score=round(overall_score, 1),
        grade=grade,
    )

    logger.info(
        "scores_calculated",
        overall=score_card.overall_score,
        grade=grade.value,
        security=score_card.security_score,
        quality=score_card.quality_score,
        findings_count=len(findings),
    )

    return score_card


def score_to_grade(score: float) -> Grade:
    """
    Map a numeric score (0–100) to a letter grade.

    Args:
        score: Numeric score between 0 and 100.

    Returns:
        The corresponding Grade enum value.
    """
    for threshold, grade in GRADE_THRESHOLDS:
        if score >= threshold:
            return grade
    return Grade.F


def _clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    """Clamp a value between minimum and maximum."""
    return max(minimum, min(maximum, value))


def get_score_breakdown(findings: list[Finding]) -> dict[str, dict[str, int]]:
    """
    Get a breakdown of findings per dimension and severity.

    Useful for detailed reporting and understanding why scores are low.

    Args:
        findings: All findings from the scan.

    Returns:
        Dict mapping dimension → {severity → count}.
    """
    breakdown: dict[str, dict[str, int]] = {}

    for finding in findings:
        dimension = CATEGORY_TO_DIMENSION.get(finding.category, "quality")
        severity = finding.severity.value

        if dimension not in breakdown:
            breakdown[dimension] = {}
        breakdown[dimension][severity] = breakdown[dimension].get(severity, 0) + 1

    return breakdown


def format_grade_color(grade: Grade) -> str:
    """Return a Rich color string for a grade."""
    grade_colors: dict[Grade, str] = {
        Grade.A_PLUS: "bright_green bold",
        Grade.A: "green",
        Grade.B: "yellow",
        Grade.C: "dark_orange",
        Grade.D: "red",
        Grade.F: "bright_red bold",
    }
    return grade_colors.get(grade, "white")
