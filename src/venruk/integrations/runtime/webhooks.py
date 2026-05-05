"""Generic webhook runtime hook."""
from __future__ import annotations

from typing import Any

from venruk.governance.runtime_hooks import GovernanceContextUpdate


class WebhookRuntimeHook:
    """Ingest arbitrary webhook payloads with source attribution."""

    def ingest_webhook(
        self, source: str, payload: dict[str, Any]
    ) -> GovernanceContextUpdate | None:
        event_id = str(payload.get("id") or payload.get("event_id") or source)
        summary = str(payload.get("message") or payload.get("summary") or source)[:200]
        severity = payload.get("severity")
        return GovernanceContextUpdate(
            event_id=event_id,
            source=f"webhook:{source}",
            annotations={
                "webhook.source": source,
                "webhook.summary": summary,
            },
            severity_override=str(severity).upper() if severity else None,
        )
