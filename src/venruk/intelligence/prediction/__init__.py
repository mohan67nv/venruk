"""
Prediction Intelligence — Business+ tier.

Trend forecasting and proactive risk detection.

Today: wraps the linear-regression TrendForecast engine from FND6.
Gen9 upgrade: replace with ARIMA/LSTM + causal models.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from venruk.intelligence.forecasting import TrendForecast, forecast_metric


@dataclass(frozen=True)
class RiskPrediction:
    metric: str
    current_value: float
    projected_30d: float
    projected_90d: float
    trend_direction: Literal["improving", "stable", "degrading"]
    days_to_target: int | None
    confidence: Literal["high", "medium", "low"]
    methodology: str
    alert_threshold: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "current_value": self.current_value,
            "projected_30d": self.projected_30d,
            "projected_90d": self.projected_90d,
            "trend_direction": self.trend_direction,
            "days_to_target": self.days_to_target,
            "confidence": self.confidence,
            "methodology": self.methodology,
            "alert_threshold": self.alert_threshold,
        }


class PredictionIntelligence:
    """
    Prediction intelligence domain — Business+ tier.

    Gen9 upgrade: replace with ARIMA/LSTM + causal models.
    """

    async def forecast_critical_findings(
        self, history: list[float], *, target: float = 0.0
    ) -> RiskPrediction:
        f = forecast_metric("critical_findings", history, target_value=target, lower_is_better=True)
        return RiskPrediction(
            metric=f.metric,
            current_value=f.current_value,
            projected_30d=f.projected_30d,
            projected_90d=f.projected_90d,
            trend_direction=f.trend_direction,
            days_to_target=f.days_to_target,
            confidence=f.confidence,
            methodology=f.methodology,
        )

    async def forecast_tech_debt(
        self, history: list[float], *, target: float = 0.0
    ) -> RiskPrediction:
        f = forecast_metric("tech_debt_score", history, target_value=target, lower_is_better=True)
        return RiskPrediction(
            metric=f.metric,
            current_value=f.current_value,
            projected_30d=f.projected_30d,
            projected_90d=f.projected_90d,
            trend_direction=f.trend_direction,
            days_to_target=f.days_to_target,
            confidence=f.confidence,
            methodology=f.methodology,
        )
