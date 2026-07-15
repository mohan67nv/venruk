"""ENG-0112 — Observability Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class ObservabilityIntelligenceView:
    slo_context: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"slo_context": self.slo_context}


def derive_observability_intelligence(workspace: EngineeringWorkspace, **_: Any) -> ObservabilityIntelligenceView:
    runtime = workspace.subdocuments.runtime
    return ObservabilityIntelligenceView(
        slo_context={
            "scan_id": workspace.scan_id,
            "runtime_hook": runtime.to_dict() if runtime else None,
            "module": "venruk.platform.slo_monitor",
        },
    )
