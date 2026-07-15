"""Delivery Intelligence service."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.analytics.dora import DORAExporter
from venruk.intelligence.services._helpers import top_recommendations
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class DeliveryIntelligence:
    sprint_planning: dict[str, Any]
    delivery_health: dict[str, Any]
    release_readiness: dict[str, Any]
    ci_summary: dict[str, Any]
    dora_metrics: dict[str, Any] | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "sprint_planning": self.sprint_planning,
            "delivery_health": self.delivery_health,
            "release_readiness": self.release_readiness,
            "ci_summary": self.ci_summary,
            "dora_metrics": self.dora_metrics,
        }


def derive_delivery_intelligence(
    workspace: EngineeringWorkspace,
    *,
    project_root: Path | str | None = None,
) -> DeliveryIntelligence:
    actions = top_recommendations(workspace)
    blocked = workspace.health.blocked_recommendations
    approval = workspace.health.approval_required
    dora: dict[str, Any] | None = None
    if project_root is not None:
        dora = DORAExporter().compute(project_root).to_dict()
    return DeliveryIntelligence(
        sprint_planning={"top_actions": actions, "capacity_hint": max(0, 5 - len(actions))},
        delivery_health={
            "review_status": workspace.health.status,
            "risk_classification": workspace.health.risk_classification,
        },
        release_readiness={
            "approval_required": approval,
            "blocked_recommendations": blocked,
            "ready": blocked == 0 and approval == 0,
        },
        ci_summary={
            "blocked": blocked,
            "policy_results": len(workspace.policy_results),
        },
        dora_metrics=dora,
    )
