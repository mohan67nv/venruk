"""ENG-0106 — Delivery Intelligence domain facade (DORA-aware)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from venruk.analytics.dora import DORAExporter
from venruk.intelligence.services.delivery import derive_delivery_intelligence
from venruk.workspace.models import EngineeringWorkspace


@runtime_checkable
class CITelemetryAdapter(Protocol):
    """Contract for live CI telemetry — plug in without code changes."""

    def fetch_pipeline_metrics(self, project_root: Path | str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class DeliveryDomainIntelligence:
    delivery: dict[str, Any]
    dora_metrics: dict[str, Any] | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "delivery": self.delivery,
            "dora_metrics": self.dora_metrics,
        }


def derive_delivery_domain_intelligence(
    workspace: EngineeringWorkspace,
    *,
    project_root: Path | str | None = None,
    trend_series: dict[str, list[dict[str, Any]]] | None = None,
    **_: Any,
) -> DeliveryDomainIntelligence:
    delivery = derive_delivery_intelligence(workspace)
    dora: dict[str, Any] | None = None
    if project_root is not None:
        dora = DORAExporter().compute(project_root).to_dict()
    return DeliveryDomainIntelligence(
        delivery=delivery.to_dict(),
        dora_metrics=dora,
    )
