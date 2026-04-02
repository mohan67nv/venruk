"""Copilot capabilities — intent-specific handlers (GA-10C)."""
from venruk.copilot.capabilities.history import HistoricalAnalysisCapability
from venruk.copilot.capabilities.recommendation import RecommendationCapability
from venruk.copilot.capabilities.risk import RiskExplanationCapability
from venruk.copilot.capabilities.search import EngineeringSearchCapability

__all__ = [
    "RiskExplanationCapability",
    "EngineeringSearchCapability",
    "HistoricalAnalysisCapability",
    "RecommendationCapability",
]
