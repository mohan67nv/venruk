"""Y32 — Reasoning layer additions: PredictionEngine, ExplainabilityEngine stubs."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


# ── Prediction Engine ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ScoredPrediction:
    metric: str
    trend_direction: Literal["improving", "stable", "degrading"]
    projected_30d: float
    days_to_target: int | None
    confidence: Literal["high", "medium", "low"]
    evidence_refs: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "trend_direction": self.trend_direction,
            "projected_30d": self.projected_30d,
            "days_to_target": self.days_to_target,
            "confidence": self.confidence,
            "evidence_refs": self.evidence_refs,
        }


class PredictionEngine:
    """
    Synthesises predictions from PredictionIntelligence with confidence scores.

    Gen9 upgrade: add ARIMA + causal model ensemble.
    """

    async def forecast(self, projection: Any) -> list[ScoredPrediction]:
        from venruk.intelligence.forecasting import forecast_metric

        forecasts: list[ScoredPrediction] = []
        if hasattr(projection, "workspace") and hasattr(projection.workspace, "findings"):
            critical_count = sum(
                1
                for f in (projection.workspace.findings or [])
                if str(getattr(f, "severity", "")).lower() in {"critical", "high"}
            )
            history = [float(critical_count)]
            result = forecast_metric("critical_findings", history, target_value=0.0, lower_is_better=True)
            forecasts.append(
                ScoredPrediction(
                    metric=result.metric,
                    trend_direction=result.trend_direction,
                    projected_30d=result.projected_30d,
                    days_to_target=result.days_to_target,
                    confidence=result.confidence,
                    evidence_refs=["findings.severity"],
                )
            )
        return forecasts


# ── Explainability Engine ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class EvidenceItem:
    ref: str
    value: Any
    source: str

    def to_dict(self) -> dict[str, Any]:
        return {"ref": self.ref, "value": self.value, "source": self.source}


@dataclass(frozen=True)
class EvidenceTrail:
    recommendation_id: str
    evidence: list[EvidenceItem]
    confidence: Literal["high", "medium", "low"]
    alternatives_considered: list[str]
    methodology: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendation_id": self.recommendation_id,
            "evidence": [e.to_dict() for e in self.evidence],
            "confidence": self.confidence,
            "alternatives_considered": self.alternatives_considered,
            "methodology": self.methodology,
        }


@dataclass(frozen=True)
class AIConclusion:
    conclusion_id: str
    summary: str
    model_identity: str
    evidence_refs: list[str]


@dataclass(frozen=True)
class Explanation:
    conclusion_id: str
    why: str
    evidence: list[EvidenceItem]
    confidence: Literal["high", "medium", "low"]
    sources: list[str]
    alternatives: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "conclusion_id": self.conclusion_id,
            "why": self.why,
            "evidence": [e.to_dict() for e in self.evidence],
            "confidence": self.confidence,
            "sources": self.sources,
            "alternatives": self.alternatives,
        }


class ExplainabilityEngine:
    """
    Every AI conclusion exposes: why, evidence, confidence, sources, alternatives.
    Non-negotiable for all AI-generated content.

    Gen6 upgrade: bind to LLM-generated explanations with snapshot-grounded evidence.
    """

    async def explain(self, conclusion: AIConclusion) -> Explanation:
        return Explanation(
            conclusion_id=conclusion.conclusion_id,
            why=conclusion.summary,
            evidence=[EvidenceItem(ref=r, value=None, source="snapshot") for r in conclusion.evidence_refs],
            confidence="high",
            sources=["deterministic-v1"],
            alternatives=[],
        )

    async def build_evidence_trail(self, recommendation: Any) -> EvidenceTrail:
        rec_id = str(getattr(recommendation, "recommendation_id", getattr(recommendation, "id", "unknown")))
        return EvidenceTrail(
            recommendation_id=rec_id,
            evidence=[],
            confidence="high",
            alternatives_considered=[],
            methodology="deterministic-v1",
        )
