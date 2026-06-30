"""
Y35 — PredictionEngine: synthesises predictions from workspace data with evidence refs.

Every ScoredPrediction cites the snapshot field paths that support it.
No prediction is emitted without at least one evidence_ref — enforced by gate.

Gen9 upgrade: replace linear regression with ARIMA/LSTM ensemble.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from venruk.intelligence.forecasting import forecast_metric
from venruk.intelligence.prediction import PredictionIntelligence, RiskPrediction


@dataclass(frozen=True)
class ScoredPrediction:
    metric: str
    current_value: float
    projected_30d: float
    trend_direction: Literal["improving", "stable", "degrading"]
    days_to_target: int | None
    confidence: Literal["high", "medium", "low"]
    evidence_refs: list[str]   # snapshot field paths — MUST be non-empty
    methodology: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "current_value": self.current_value,
            "projected_30d": self.projected_30d,
            "trend_direction": self.trend_direction,
            "days_to_target": self.days_to_target,
            "confidence": self.confidence,
            "evidence_refs": self.evidence_refs,
            "methodology": self.methodology,
        }

    def has_evidence(self) -> bool:
        return len(self.evidence_refs) > 0


class PredictionEngine:
    """
    Synthesises predictions from the workspace with confidence scores and evidence refs.

    Contract: every ScoredPrediction emitted has len(evidence_refs) >= 1.
    Predictions without evidence are silently suppressed (not emitted).

    Gen9 upgrade: replace forecast_metric with ARIMA/LSTM ensemble.
    """

    def __init__(self) -> None:
        self._pred = PredictionIntelligence()

    async def forecast(self, workspace: Any) -> list[ScoredPrediction]:
        """
        Derive forecasts from workspace findings and risk metrics.
        Workspace may be an EngineeringWorkspace or any object with findings/risk attributes.
        """
        results: list[ScoredPrediction] = []

        # ── Critical findings trend ───────────────────────────────────────────
        findings = getattr(workspace, "findings", None) or []
        critical_count = sum(
            1 for f in findings
            if str(getattr(f, "severity", "")).lower() in {"critical", "high"}
        )
        if critical_count > 0 or findings:
            history = [float(critical_count)]
            f = forecast_metric("critical_findings", history, target_value=0.0, lower_is_better=True)
            pred = ScoredPrediction(
                metric=f.metric,
                current_value=f.current_value,
                projected_30d=f.projected_30d,
                trend_direction=f.trend_direction,
                days_to_target=f.days_to_target,
                confidence=f.confidence,
                evidence_refs=["findings.severity", "findings.count"],
                methodology=f.methodology,
            )
            if pred.has_evidence():
                results.append(pred)

        # ── Security score trend ──────────────────────────────────────────────
        summary = getattr(workspace, "repository_summary", None)
        if summary is not None:
            score = float(getattr(summary, "security_score", 0.0) or 0.0)
            if score > 0:
                history = [score]
                f = forecast_metric("security_score", history, target_value=100.0, lower_is_better=False)
                pred = ScoredPrediction(
                    metric="security_score",
                    current_value=f.current_value,
                    projected_30d=f.projected_30d,
                    trend_direction=f.trend_direction,
                    days_to_target=f.days_to_target,
                    confidence=f.confidence,
                    evidence_refs=["repository_summary.security_score"],
                    methodology=f.methodology,
                )
                if pred.has_evidence():
                    results.append(pred)

        # ── Tech debt score trend ─────────────────────────────────────────────
        tech_debt = getattr(workspace, "tech_debt_score", None)
        if tech_debt is not None:
            f = forecast_metric("tech_debt_score", [float(tech_debt)], target_value=0.0, lower_is_better=True)
            pred = ScoredPrediction(
                metric="tech_debt_score",
                current_value=f.current_value,
                projected_30d=f.projected_30d,
                trend_direction=f.trend_direction,
                days_to_target=f.days_to_target,
                confidence=f.confidence,
                evidence_refs=["workspace.tech_debt_score"],
                methodology=f.methodology,
            )
            if pred.has_evidence():
                results.append(pred)

        return results
