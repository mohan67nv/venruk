"""Unit tests — recommendation serialization for Face widgets."""
from __future__ import annotations

from dataclasses import dataclass

from venruk.intelligence.services.serialization import recommendation_action_item
from venruk.intelligence.services._helpers import top_recommendations


@dataclass(frozen=True)
class _Inner:
    title: str
    priority: str
    effort: str
    confidence: float
    severity: str
    recommendation_id: str = "rec.test"


@dataclass(frozen=True)
class _Governance:
    reasoning: str = "Policy evaluated dependency risk."


@dataclass(frozen=True)
class _Governed:
    recommendation: _Inner
    governance: _Governance
    governed_id: str = "gov.test"


@dataclass(frozen=True)
class _Workspace:
    recommendations: tuple[_Governed, ...]


def test_recommendation_action_item_unwraps_governed_recommendation() -> None:
    item = recommendation_action_item(
        _Governed(
            recommendation=_Inner(
                title="Remediate dependency: gitpython",
                priority="p2",
                effort="small",
                confidence=0.9,
                severity="medium",
            ),
            governance=_Governance(),
        )
    )
    assert item["title"] == "Remediate dependency: gitpython"
    assert item["priority"] == "p2"
    assert item["effort_band"] == "small"
    assert "GovernedRecommendation" not in item["title"]


def test_top_recommendations_never_emits_repr() -> None:
    ws = _Workspace(
        recommendations=(
            _Governed(
                recommendation=_Inner(
                    title="Fix SSRF in dashboard shell",
                    priority="p1",
                    effort="small",
                    confidence=0.75,
                    severity="high",
                ),
                governance=_Governance(),
            ),
        )
    )
    items = top_recommendations(ws, limit=5)  # type: ignore[arg-type]
    assert items[0]["title"] == "Fix SSRF in dashboard shell"
