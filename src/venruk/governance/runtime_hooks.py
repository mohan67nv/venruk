"""Runtime governance hook interfaces — foundation for P5-E4 extensions."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Protocol


class RuntimeEventType(str, Enum):
    INCIDENT = "incident"
    ALERT = "alert"
    DEPLOYMENT = "deployment"
    AUDIT = "audit"
    WEBHOOK = "webhook"
    CONTAINER_SIGNING = "container_signing"


@dataclass(frozen=True)
class RuntimeEvent:
    event_type: RuntimeEventType
    source: str
    payload: dict[str, Any]
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    event_id: str = ""


@dataclass(frozen=True)
class GovernanceContextUpdate:
    """Optional context injected by runtime hooks into governance evaluation."""

    event_id: str
    source: str
    annotations: dict[str, str] = field(default_factory=dict)
    severity_override: str | None = None


class RuntimeEventHook(Protocol):
    def on_runtime_event(self, event: RuntimeEvent) -> GovernanceContextUpdate | None: ...


class DeploymentEventHook(Protocol):
    def on_deployment(self, event: RuntimeEvent) -> GovernanceContextUpdate | None: ...


class DatadogHook(Protocol):
    def ingest_datadog(self, payload: dict[str, Any]) -> GovernanceContextUpdate | None: ...


class SentryHook(Protocol):
    def ingest_sentry(self, payload: dict[str, Any]) -> GovernanceContextUpdate | None: ...


class WebhookHook(Protocol):
    def ingest_webhook(self, source: str, payload: dict[str, Any]) -> GovernanceContextUpdate | None: ...


class ContainerSigningHook(Protocol):
    def verify_container(self, digest: str, metadata: dict[str, Any]) -> GovernanceContextUpdate | None: ...


class AuditEventHook(Protocol):
    def on_audit_event(self, event: RuntimeEvent) -> GovernanceContextUpdate | None: ...


@dataclass
class RuntimeHookRegistry:
    """Registry for future runtime governance hook implementations."""

    runtime_hooks: list[RuntimeEventHook] = field(default_factory=list)
    deployment_hooks: list[DeploymentEventHook] = field(default_factory=list)
    datadog_hooks: list[DatadogHook] = field(default_factory=list)
    sentry_hooks: list[SentryHook] = field(default_factory=list)
    webhook_hooks: list[WebhookHook] = field(default_factory=list)
    container_hooks: list[ContainerSigningHook] = field(default_factory=list)
    audit_hooks: list[AuditEventHook] = field(default_factory=list)

    def register_runtime(self, hook: RuntimeEventHook) -> None:
        self.runtime_hooks.append(hook)

    def register_deployment(self, hook: DeploymentEventHook) -> None:
        self.deployment_hooks.append(hook)

    def register_datadog(self, hook: DatadogHook) -> None:
        self.datadog_hooks.append(hook)

    def register_sentry(self, hook: SentryHook) -> None:
        self.sentry_hooks.append(hook)

    def register_webhook(self, hook: WebhookHook) -> None:
        self.webhook_hooks.append(hook)

    def register_container(self, hook: ContainerSigningHook) -> None:
        self.container_hooks.append(hook)

    def register_audit(self, hook: AuditEventHook) -> None:
        self.audit_hooks.append(hook)

    @property
    def hook_count(self) -> int:
        return (
            len(self.runtime_hooks)
            + len(self.deployment_hooks)
            + len(self.datadog_hooks)
            + len(self.sentry_hooks)
            + len(self.webhook_hooks)
            + len(self.container_hooks)
            + len(self.audit_hooks)
        )


_global_hooks: RuntimeHookRegistry | None = None


def get_runtime_hook_registry() -> RuntimeHookRegistry:
    global _global_hooks
    if _global_hooks is None:
        _global_hooks = RuntimeHookRegistry()
    return _global_hooks


def reset_runtime_hook_registry() -> None:
    global _global_hooks
    _global_hooks = None
