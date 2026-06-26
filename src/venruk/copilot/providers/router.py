"""ModelRouter — cost-aware provider dispatch (GA-10 v2.0)."""
from __future__ import annotations

from venruk.copilot.planner.models import ProviderRequirements
from venruk.copilot.providers.base import ModelProvider
from venruk.copilot.providers.policies import ProviderSelectionPolicy
from venruk.copilot.providers.registry import ProviderRegistry


class ModelRouter:
    FALLBACK_CHAIN: tuple[str, ...] = ("deepseek", "anthropic", "openai", "local", "mock")

    def __init__(
        self,
        registry: ProviderRegistry | None = None,
        policy: ProviderSelectionPolicy | None = None,
    ) -> None:
        self._registry = registry or ProviderRegistry()
        self._policy = policy or ProviderSelectionPolicy()

    @classmethod
    def with_defaults(cls) -> "ModelRouter":
        from venruk.copilot.providers.ai_adapter import AIProviderAdapter
        from venruk.copilot.providers.mock import MockProvider

        router = cls()
        router._registry.register(MockProvider())
        try:
            from venruk.ai.providers import DeepSeekProvider, GLMProvider, LocalProvider
            from venruk.copilot.providers.anthropic import AnthropicProvider
            from venruk.copilot.providers.google import GoogleProvider
            from venruk.copilot.providers.mistral import MistralProvider

            router._registry.register(AIProviderAdapter(DeepSeekProvider(), "deepseek"))
            router._registry.register(AIProviderAdapter(GLMProvider(), "glm"))
            router._registry.register(AIProviderAdapter(LocalProvider(), "local", offline=True))
            router._registry.register(GoogleProvider())
            router._registry.register(AnthropicProvider())
            router._registry.register(MistralProvider())
            from venruk.copilot.providers.openai import OpenAIProvider
            from venruk.copilot.providers.local import LocalProvider as CopilotLocalProvider

            router._registry.register(OpenAIProvider())
            router._registry.register(CopilotLocalProvider())
        except Exception:
            pass
        return router

    def route(self, requirements: ProviderRequirements) -> ModelProvider:
        primary = self._policy.select(self._registry, requirements)
        if self._registry.has(primary):
            return self._registry.get(primary)
        for pid in self.FALLBACK_CHAIN:
            if self._registry.has(pid):
                return self._registry.get(pid)
        return self._registry.get("mock")
