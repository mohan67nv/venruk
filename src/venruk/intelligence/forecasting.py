"""
Predictive Trend Engine — extrapolates from current trajectory.

Today: linear regression on last 30 data points.
Gen9: ARIMA/LSTM on longer time series with causal models.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class TrendForecast:
    metric: str
    current_value: float
    projected_30d: float
    projected_90d: float
    trend_direction: Literal["improving", "stable", "degrading"]
    days_to_target: int | None
    target_value: float | None
    confidence: Literal["high", "medium", "low"]
    methodology: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "current_value": self.current_value,
            "projected_30d": self.projected_30d,
            "projected_90d": self.projected_90d,
            "trend_direction": self.trend_direction,
            "days_to_target": self.days_to_target,
            "target_value": self.target_value,
            "confidence": self.confidence,
            "methodology": self.methodology,
        }

    @property
    def days_to_target_label(self) -> str:
        if self.days_to_target is None:
            return "unknown"
        return f"At current pace, target in {self.days_to_target} days."


def _linear_regression(values: list[float]) -> tuple[float, float]:
    """Return (slope, intercept) of least-squares fit over evenly-spaced points."""
    n = len(values)
    if n < 2:
        return 0.0, values[0] if values else 0.0
    x_mean = (n - 1) / 2.0
    y_mean = sum(values) / n
    num = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(values))
    den = sum((i - x_mean) ** 2 for i in range(n))
    slope = num / den if den else 0.0
    intercept = y_mean - slope * x_mean
    return slope, intercept


def forecast_metric(
    metric: str,
    history: list[float],
    *,
    target_value: float | None = None,
    lower_is_better: bool = True,
) -> TrendForecast:
    """
    Linear regression over up to 30 historical data points.

    Gen9 upgrade path: replace _linear_regression with an ARIMA/LSTM
    model over a longer time series with causal feature inputs
    (team size, deployment frequency, incident rate).
    """
    window = history[-30:] if len(history) > 30 else history
    slope, intercept = _linear_regression(window)

    n = len(window)
    current = window[-1] if window else 0.0
    projected_30d = intercept + slope * (n - 1 + 30)
    projected_90d = intercept + slope * (n - 1 + 90)

    if abs(slope) < 1e-6:
        direction: Literal["improving", "stable", "degrading"] = "stable"
    elif (lower_is_better and slope < 0) or (not lower_is_better and slope > 0):
        direction = "improving"
    else:
        direction = "degrading"

    days_to_target: int | None = None
    if target_value is not None and abs(slope) > 1e-6:
        steps = (target_value - intercept - slope * (n - 1)) / slope
        if steps > 0:
            days_to_target = int(steps)

    confidence: Literal["high", "medium", "low"] = (
        "high" if len(window) >= 20 else "medium" if len(window) >= 7 else "low"
    )

    return TrendForecast(
        metric=metric,
        current_value=round(current, 4),
        projected_30d=round(projected_30d, 4),
        projected_90d=round(projected_90d, 4),
        trend_direction=direction,
        days_to_target=days_to_target,
        target_value=target_value,
        confidence=confidence,
        methodology="linear-regression-v1",
    )
