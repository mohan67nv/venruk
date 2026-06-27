"""Unit tests — runtime integrations (Wave C)."""
from __future__ import annotations

from venruk.governance.runtime_hooks import reset_runtime_hook_registry
from venruk.integrations.runtime import (
    DatadogRuntimeHook,
    DeploymentNotificationHook,
    RuntimeIntegrationBridge,
    SentryRuntimeHook,
    WebhookRuntimeHook,
    get_runtime_bridge,
)
from venruk.governance.runtime_hooks import RuntimeEvent, RuntimeEventType


def test_datadog_hook_maps_severity() -> None:
    hook = DatadogRuntimeHook()
    update = hook.ingest_datadog({"title": "CPU high", "priority": "p1", "id": "dd-1"})
    assert update is not None
    assert update.source == "datadog"
    assert update.severity_override == "CRITICAL"


def test_sentry_hook_maps_level() -> None:
    hook = SentryRuntimeHook()
    update = hook.ingest_sentry({"issue": {"id": "s-1", "title": "NullPointer", "level": "error"}})
    assert update is not None
    assert update.severity_override == "HIGH"


def test_webhook_hook() -> None:
    hook = WebhookRuntimeHook()
    update = hook.ingest_webhook("pagerduty", {"id": "pd-1", "message": "Incident", "severity": "high"})
    assert update is not None
    assert "pagerduty" in update.source


def test_deployment_hook() -> None:
    hook = DeploymentNotificationHook()
    event = RuntimeEvent(
        event_type=RuntimeEventType.DEPLOYMENT,
        source="ci",
        payload={"environment": "prod", "version": "1.2.3", "service": "api"},
    )
    update = hook.on_deployment(event)
    assert update is not None
    assert update.annotations["deployment.environment"] == "prod"


def test_runtime_bridge_registers_hooks() -> None:
    reset_runtime_hook_registry()
    bridge = RuntimeIntegrationBridge()
    bridge.register_defaults()
    update = bridge.ingest_datadog({"id": "x", "title": "test"})
    assert update is not None
    assert get_runtime_bridge().datadog is not None
