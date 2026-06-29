"""Engineering Intelligence Services — deterministic grouped derivations."""

from __future__ import annotations

from typing import Any

__all__ = [
    "RepositoryIntelligence",
    "EngineeringIntelligence",
    "DeliveryIntelligence",
    "RiskIntelligence",
    "RecommendationIntelligence",
    "IntelligenceBundle",
    "derive_intelligence",
]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from venruk.intelligence.services import bundle as _bundle

        return getattr(_bundle, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
