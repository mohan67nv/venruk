"""Sentry runtime hook — ingests issue/event payloads."""
from __future__ import annotations

from typing import Any

from venruk.governance.runtime_hooks import GovernanceContextUpdate


class SentryRuntimeHook:
    """Live Sentry issue ingestion."""

    def ingest_sentry(self, payload: dict[str, Any]) -> GovernanceContextUpdate | None:
        issue = payload.get("issue") or payload
        event_id = str(issue.get("id") or issue.get("event_id") or "sentry-unknown")
        title = issue.get("title") or issue.get("message", "Sentry event")
        level = issue.get("level", "error")
        return GovernanceContextUpdate(
            event_id=event_id,
            source="sentry",
            annotations={
                "sentry.title": str(title)[:200],
                "sentry.level": str(level),
                "sentry.project": str(issue.get("project", "")),
            },
            severity_override=_map_level(level),
        )


def _map_level(level: Any) -> str | None:
    s = str(level).lower()
    if s == "fatal":
        return "CRITICAL"
    if s == "error":
        return "HIGH"
    if s == "warning":
        return "MEDIUM"
    return None
