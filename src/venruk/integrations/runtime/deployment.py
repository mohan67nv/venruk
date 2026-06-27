"""Deployment notification runtime hook."""
from __future__ import annotations

from venruk.governance.runtime_hooks import GovernanceContextUpdate, RuntimeEvent


class DeploymentNotificationHook:
    """Process deployment events and emit governance context updates."""

    def on_deployment(self, event: RuntimeEvent) -> GovernanceContextUpdate | None:
        env = event.payload.get("environment", "unknown")
        version = event.payload.get("version") or event.payload.get("tag", "")
        service = event.payload.get("service") or event.source
        return GovernanceContextUpdate(
            event_id=event.event_id or f"deploy-{service}-{version}",
            source="deployment",
            annotations={
                "deployment.environment": str(env),
                "deployment.version": str(version),
                "deployment.service": str(service),
            },
        )
