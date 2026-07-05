"""ENG-0206 — Comparative decision models (canonical authority: reasoning/).

Sprint 3 consolidated decision intelligence under ``venruk.reasoning``. These
dataclasses are the canonical home; ``venruk.intelligence.decision_intelligence.models``
re-exports them for backward compatibility (ADR-009 / V-02).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

DECISION_INTELLIGENCE_VERSION: str = "decision-intelligence/1.0"


@dataclass(frozen=True)
class DecisionOption:
    """A single remedial path with explicit tradeoffs (Face S9 exit gate)."""

    option_id: str
    label: str
    title: str
    impact: str
    risk: str
    cost: str
    delay: str
    confidence: float
    evidence: tuple[str, ...] = ()
    recommended: bool = False
    explainability_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "option_id": self.option_id,
            "label": self.label,
            "title": self.title,
            "impact": self.impact,
            "risk": self.risk,
            "cost": self.cost,
            "delay": self.delay,
            "confidence": self.confidence,
            "evidence": list(self.evidence),
            "recommended": self.recommended,
            "explainability_id": self.explainability_id,
        }


@dataclass(frozen=True)
class ComparativeDecision:
    """A finding-level decision with ≥2 ranked options."""

    decision_id: str
    title: str
    severity: str
    finding_id: str
    recommendation_id: str
    options: tuple[DecisionOption, ...] = ()
    explainability_id: str = ""
    version: str = DECISION_INTELLIGENCE_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "title": self.title,
            "severity": self.severity,
            "finding_id": self.finding_id,
            "recommendation_id": self.recommendation_id,
            "options": [option.to_dict() for option in self.options],
            "explainability_id": self.explainability_id,
            "version": self.version,
        }

    @property
    def option_count(self) -> int:
        return len(self.options)
