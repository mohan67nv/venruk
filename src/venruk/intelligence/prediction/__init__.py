"""
Prediction Intelligence — deprecated re-export from reasoning/ (Sprint 3).

Trend forecasting and proactive risk detection.
"""
from __future__ import annotations

import warnings

from venruk.reasoning.prediction_models import (
    PortfolioRiskForecast,
    PredictionIntelligence,
    RiskPrediction,
)

warnings.warn(
    "venruk.intelligence.prediction is deprecated; "
    "use venruk.reasoning.prediction_models or PredictionEngine",
    DeprecationWarning,
    stacklevel=2,
)

__all__ = [
    "RiskPrediction",
    "PortfolioRiskForecast",
    "PredictionIntelligence",
]
