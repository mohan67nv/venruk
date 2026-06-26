"""Provider selection policies."""
from __future__ import annotations

import os

from venruk.copilot.planner.models import ProviderRequirements
from venruk.copilot.providers.registry import ProviderRegistry


class ProviderSelectionPolicy:
    def select(self, registry: ProviderRegistry, requirements: ProviderRequirements) -> str:
        if requirements.require_offline:
            if registry.has("local"):
                return "local"
            return "mock"
        if requirements.provider_id != "auto" and registry.has(requirements.provider_id):
            return requirements.provider_id
        if os.getenv("DEEPSEEK_API_KEY") and registry.has("deepseek"):
            return "deepseek"
        if os.getenv("ANTHROPIC_API_KEY") and registry.has("anthropic"):
            return "anthropic"
        if os.getenv("OPENAI_API_KEY") and registry.has("openai"):
            return "openai"
        if registry.has("local"):
            return "local"
        return "mock"
