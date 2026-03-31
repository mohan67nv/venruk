"""Runtime bridge — design-time ↔ production-time (Phase 5 Layer 2)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IncidentCorrelation:
    incident_id: str
    finding_ids: tuple[str, ...]
    attack_path_ids: tuple[str, ...]
    service_name: str = ""


class RuntimeBridge:
    """Link Datadog/Sentry incidents to code intelligence."""

    def correlate_incident(
        self,
        incident: dict[str, Any],
        scan_result: Any,
    ) -> IncidentCorrelation:
        finding_ids: list[str] = []
        stack = incident.get("stack_trace", "") or incident.get("message", "")
        for finding in getattr(scan_result, "findings", []):
            loc = getattr(finding, "location", None)
            if loc and getattr(loc, "file_path", "") in stack:
                finding_ids.append(finding.id)
        return IncidentCorrelation(
            incident_id=str(incident.get("id", "unknown")),
            finding_ids=tuple(finding_ids),
            attack_path_ids=(),
            service_name=str(incident.get("service", "")),
        )
