"""Grouped Engineering Intelligence Services — deterministic derivations."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.intelligence.services.delivery import DeliveryIntelligence, derive_delivery_intelligence
from venruk.intelligence.services.engineering import EngineeringIntelligence, derive_engineering_intelligence
from venruk.intelligence.services.recommendations import (
    RecommendationIntelligence,
    derive_recommendation_intelligence,
)
from venruk.intelligence.services.repository import RepositoryIntelligence, derive_repository_intelligence
from venruk.intelligence.services.risk import RiskIntelligence, derive_risk_intelligence
from venruk.workspace.models import EngineeringWorkspace

if TYPE_CHECKING:
    pass

# Re-export types for backward compatibility
__all__ = [
    "RepositoryIntelligence",
    "EngineeringIntelligence",
    "DeliveryIntelligence",
    "RiskIntelligence",
    "RecommendationIntelligence",
    "IntelligenceBundle",
    "derive_intelligence",
]


@dataclass(frozen=True)
class IntelligenceBundle:
    repository: RepositoryIntelligence
    engineering: EngineeringIntelligence
    delivery: DeliveryIntelligence
    risk: RiskIntelligence
    recommendations: RecommendationIntelligence
    knowledge_graph: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "repository": self.repository.to_dict(),
            "engineering": self.engineering.to_dict(),
            "delivery": self.delivery.to_dict(),
            "risk": self.risk.to_dict(),
            "recommendations": self.recommendations.to_dict(),
        }
        if self.knowledge_graph is not None:
            payload["knowledge_graph"] = self.knowledge_graph
        return payload


def _build_intelligence_bundle(
    workspace: EngineeringWorkspace,
    *,
    project_root: Path | str | None = None,
    trend_series: dict[str, list[dict[str, Any]]] | None = None,
) -> IntelligenceBundle:
    """Internal bundle builder — called by IntelligenceCoordinator."""
    series = trend_series
    if series is None and project_root is not None:
        from venruk.contracts.trend_store import TrendStore

        series = TrendStore(project_root).all_series()

    from venruk.intelligence.knowledge_graph_query import query_knowledge_graph

    graph = query_knowledge_graph(workspace, kind="summary")
    return IntelligenceBundle(
        repository=derive_repository_intelligence(workspace),
        engineering=derive_engineering_intelligence(workspace, project_root=project_root),
        delivery=derive_delivery_intelligence(workspace, project_root=project_root),
        risk=derive_risk_intelligence(workspace, trend_series=series),
        recommendations=derive_recommendation_intelligence(workspace),
        knowledge_graph=graph.to_dict(),
    )


def derive_intelligence(
    workspace: EngineeringWorkspace,
    *,
    project_root: Path | str | None = None,
    trend_series: dict[str, list[dict[str, Any]]] | None = None,
) -> IntelligenceBundle:
    """Derive grouped intelligence — delegates to IntelligenceCoordinator."""
    from venruk.intelligence.coordinator import get_intelligence_coordinator

    return get_intelligence_coordinator().derive(
        workspace,
        project_root=project_root,
        trend_series=trend_series,
    )
