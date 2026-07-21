"""P-03 — widget tier guard contract (mirrors widget-permissions.ts)."""

from __future__ import annotations

EXECUTIVE_WIDGETS = frozenset(
    {
        "executive-summary",
        "executive-kpi-strip",
        "executive-risk-posture",
        "executive-decisions",
    }
)

FLEET_WIDGETS = frozenset(
    {
        "fleet-health",
        "pipeline-health",
        "deployment-health",
        "repository-ranking",
        "portfolio-trend",
        "benchmark-against-fleet",
        "language-distribution",
        "dependency-graph",
        "ownership",
    }
)

ADVANCED_INTEL_WIDGETS = frozenset(
    {
        "prediction",
        "explainability",
        "confidence-breakdown",
        "root-cause",
        "blast-radius",
        "correlation",
        "similar-issue",
        "source-attribution",
        "recommendation-impact",
    }
)


def _blocked_for_tier(tier: str) -> frozenset[str]:
    normalized = tier.lower()
    if normalized in {"community", "free"}:
        return EXECUTIVE_WIDGETS | FLEET_WIDGETS | ADVANCED_INTEL_WIDGETS
    if normalized == "pro":
        return FLEET_WIDGETS | ADVANCED_INTEL_WIDGETS
    if normalized == "team":
        return ADVANCED_INTEL_WIDGETS
    return frozenset()


def test_community_tier_blocks_fleet_and_executive_widgets() -> None:
    blocked = _blocked_for_tier("community")
    assert "fleet-health" in blocked
    assert "executive-summary" in blocked
    assert "prediction" in blocked


def test_business_tier_allows_engineering_widgets() -> None:
    blocked = _blocked_for_tier("business")
    assert "decision-queue" not in blocked
    assert "engineering-brief" not in blocked
    assert "fleet-health" not in blocked


def test_team_tier_allows_fleet_not_advanced_intel() -> None:
    blocked = _blocked_for_tier("team")
    assert "fleet-health" not in blocked
    assert "prediction" in blocked
