"""Copilot configuration and DeploymentProfile hooks."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.copilot.models import OutputFormat


@dataclass(frozen=True)
class CopilotConfig:
    model_provider: str = "auto"
    max_tokens: int = 4096
    default_output_format: OutputFormat = OutputFormat.MARKDOWN
    organization_id: str = "default"
    tenant_id: str = "default"
    billing_tier: str = "free"
    enable_streaming: bool = False
    context_cache_ttl_seconds: int = 300
    max_messages_per_session: int = 200
    provider_preferences: tuple[str, ...] = ("mock", "deepseek", "anthropic", "openai", "local")
    capability_overrides: tuple[str, ...] = ()
    deployment_profile: str = "solo"


@dataclass
class DeploymentProfileHooks:
    """Organization-specific capability overrides (Part 5 marketplace seam)."""

    profile: str
    enabled_capabilities: tuple[str, ...] = ()
    disabled_capabilities: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def apply_to_registry(self, registry: Any) -> None:
        from venruk.copilot.models import CapabilityLifecycle

        for cap_id in self.disabled_capabilities:
            if registry.has(cap_id):
                registry.set_lifecycle(cap_id, CapabilityLifecycle.DISABLED)
        for cap_id in self.enabled_capabilities:
            if registry.has(cap_id):
                registry.set_lifecycle(cap_id, CapabilityLifecycle.ACTIVE)
