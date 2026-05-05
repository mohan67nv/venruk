"""Datadog runtime hook — ingests alert payloads into governance context."""
from __future__ import annotations

from typing import Any

from venruk.governance.runtime_hooks import GovernanceContextUpdate


class DatadogRuntimeHook:
    """Live Datadog alert ingestion (composition with governance hooks)."""

    def ingest_datadog(self, payload: dict[str, Any]) -> GovernanceContextUpdate | None:
        alert_type = payload.get("alert_type") or payload.get("event_type", "alert")
        title = payload.get("title") or payload.get("body", "")[:80]
        severity = payload.get("priority") or payload.get("severity", "unknown")
        event_id = str(payload.get("id") or payload.get("alert_id") or title)
        return GovernanceContextUpdate(
            event_id=event_id,
            source="datadog",
            annotations={
                "datadog.alert_type": str(alert_type),
                "datadog.title": str(title)[:200],
                "datadog.severity": str(severity),
            },
            severity_override=_map_severity(severity),
        )


def _map_severity(severity: Any) -> str | None:
    s = str(severity).lower()
    if s in ("p1", "critical", "1"):
        return "CRITICAL"
    if s in ("p2", "high", "2"):
        return "HIGH"
    return None
