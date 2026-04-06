"""Copilot configuration."""
from __future__ import annotations

from dataclasses import dataclass, field

from venruk.copilot.models import OutputFormat


@dataclass(frozen=True)
class CopilotConfig:
    model_provider: str = "auto"
    max_tokens: int = 4096
    default_output_format: OutputFormat = OutputFormat.MARKDOWN
    organization_id: str = "default"
    tenant_id: str = "default"
    enable_streaming: bool = False
    context_cache_ttl_seconds: int = 300
    max_messages_per_session: int = 200
    provider_preferences: tuple[str, ...] = ("mock", "deepseek", "anthropic", "openai", "local")
