"""Bridge governance runtime hooks with workspace runtime sync."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from venruk.app.workspace_service import WorkspaceService
from venruk.governance.runtime_hooks import (
    GovernanceContextUpdate,
    RuntimeEvent,
    RuntimeEventType,
    get_runtime_hook_registry,
)
from venruk.integrations.runtime.container import ContainerSigningCorrelator
from venruk.integrations.runtime.correlation import RuntimeCorrelator
from venruk.integrations.runtime.datadog import DatadogRuntimeHook
from venruk.integrations.runtime.deployment import DeploymentNotificationHook
from venruk.integrations.runtime.kubernetes import KubernetesInventoryEnricher
from venruk.integrations.runtime.sentry import SentryRuntimeHook
from venruk.integrations.runtime.snapshot_map import resolve_scan_for_commit
from venruk.integrations.runtime.webhooks import WebhookRuntimeHook
from venruk.workspace.runtime import RuntimeEvent as WorkspaceRuntimeEvent
from venruk.workspace.runtime import RuntimeEventType as WorkspaceEventType
from venruk.workspace.runtime import get_runtime_registry


@dataclass
class RuntimeIntegrationBridge:
    """Wire live runtime providers into governance + workspace event buses."""

    datadog: DatadogRuntimeHook = field(default_factory=DatadogRuntimeHook)
    sentry: SentryRuntimeHook = field(default_factory=SentryRuntimeHook)
    webhooks: WebhookRuntimeHook = field(default_factory=WebhookRuntimeHook)
    deployment: DeploymentNotificationHook = field(default_factory=DeploymentNotificationHook)
    correlator: RuntimeCorrelator = field(default_factory=RuntimeCorrelator)
    container: ContainerSigningCorrelator = field(default_factory=ContainerSigningCorrelator)
    kubernetes: KubernetesInventoryEnricher = field(default_factory=KubernetesInventoryEnricher)
    _registered: bool = False
    _project_root: Path | None = None

    def register_defaults(self) -> None:
        if self._registered:
            return
        reg = get_runtime_hook_registry()
        reg.register_datadog(self.datadog)
        reg.register_sentry(self.sentry)
        reg.register_webhook(self.webhooks)
        reg.register_deployment(self.deployment)
        reg.register_container(self.container)
        self._registered = True

    def set_project_root(self, project_root: Path | str) -> None:
        self._project_root = Path(project_root).resolve()

    def _workspace(self):
        if self._project_root is None:
            return None
        return WorkspaceService().build(self._project_root, persist=False, notify_runtime=False)

    def ingest_datadog(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.register_defaults()
        update = self.datadog.ingest_datadog(payload)
        correlation = self._correlate("datadog", payload, update)
        self._emit_workspace("datadog", payload, correlation)
        return {"context_update": update.__dict__ if update else None, "correlation": correlation}

    def ingest_sentry(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.register_defaults()
        update = self.sentry.ingest_sentry(payload)
        correlation = self._correlate("sentry", payload, update)
        self._emit_workspace("sentry", payload, correlation)
        return {"context_update": update.__dict__ if update else None, "correlation": correlation}

    def ingest_webhook(self, source: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.register_defaults()
        update = self.webhooks.ingest_webhook(source, payload)
        correlation = self._correlate(f"webhook:{source}", payload, update)
        self._emit_workspace(f"webhook:{source}", payload, correlation)
        return {"context_update": update.__dict__ if update else None, "correlation": correlation}

    def notify_deployment(self, payload: dict[str, Any], *, source: str = "ci") -> dict[str, Any]:
        self.register_defaults()
        sha = payload.get("commit_sha") or payload.get("sha") or payload.get("head_sha")
        scan_map: dict[str, Any] = {}
        if sha and self._project_root:
            scan_map = resolve_scan_for_commit(self._project_root, str(sha))
            payload = {**payload, "scan_id": scan_map.get("scan_id", "")}
        event = RuntimeEvent(
            event_type=RuntimeEventType.DEPLOYMENT,
            source=source,
            payload=payload,
        )
        update = self.deployment.on_deployment(event)
        correlation = self._correlate("deployment", payload, update)
        self._emit_workspace("deployment", payload, correlation)
        return {
            "context_update": update.__dict__ if update else None,
            "scan_mapping": scan_map,
            "correlation": correlation,
        }

    def ingest_container(self, digest: str, metadata: dict[str, Any]) -> dict[str, Any]:
        self.register_defaults()
        root = str(self._project_root) if self._project_root else None
        update = self.container.correlate(digest=digest, metadata=metadata, project_root=root)
        correlation = self._correlate("container_signing", {"digest": digest, **metadata}, update)
        return {"context_update": update.__dict__ if update else None, "correlation": correlation}

    def ingest_kubernetes(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.register_defaults()
        update = self.kubernetes.ingest(payload)
        correlation = self._correlate("kubernetes_inventory", payload, update)
        return {"context_update": update.__dict__ if update else None, "correlation": correlation}

    def _correlate(
        self,
        source: str,
        payload: dict[str, Any],
        update: GovernanceContextUpdate | None,
    ) -> dict[str, Any] | None:
        ws = self._workspace()
        if ws is None:
            return None
        result = self.correlator.correlate(ws, source=source, payload=payload, governance_update=update)
        return result.to_dict()

    def _emit_workspace(
        self,
        source: str,
        payload: dict[str, Any],
        correlation: dict[str, Any] | None,
    ) -> None:
        ws_reg = get_runtime_registry()
        ws_reg.emit(
            WorkspaceRuntimeEvent(
                event_type=WorkspaceEventType.WORKSPACE_REFRESH,
                workspace_id=payload.get("workspace_id", "global"),
                payload={
                    "source": source,
                    "correlated_findings": (correlation or {}).get("finding_count", 0),
                },
            )
        )


_global_bridge: RuntimeIntegrationBridge | None = None


def get_runtime_bridge() -> RuntimeIntegrationBridge:
    global _global_bridge
    if _global_bridge is None:
        _global_bridge = RuntimeIntegrationBridge()
        _global_bridge.register_defaults()
    return _global_bridge
