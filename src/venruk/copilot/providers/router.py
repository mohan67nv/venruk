"""ModelRouter — cost-aware provider dispatch (GA-10B)."""
from __future__ import annotations

import os
from typing import Any


class ModelRouter:
    """Select AI provider by preference and availability."""

    def __init__(self, preference: str = "auto") -> None:
        self.preference = preference

    def resolve(self) -> Any:
        pref = self.preference
        if pref == "auto":
            if os.getenv("DEEPSEEK_API_KEY"):
                pref = "deepseek"
            elif os.getenv("OPENAI_API_KEY"):
                pref = "openai"
            elif os.getenv("ANTHROPIC_API_KEY"):
                pref = "anthropic"
            elif os.getenv("GLM_API_KEY"):
                pref = "glm"
            else:
                pref = "mock"

        if pref == "mock":
            from venruk.copilot.providers.mock import MockProvider
            return MockProvider()

        from venruk.copilot.providers.ai_adapter import AIProviderAdapter

        if pref == "deepseek":
            from venruk.ai.providers import DeepSeekProvider
            return AIProviderAdapter(DeepSeekProvider())
        if pref == "glm":
            from venruk.ai.providers import GLMProvider
            return AIProviderAdapter(GLMProvider())
        if pref == "local":
            from venruk.ai.providers import LocalProvider
            return AIProviderAdapter(LocalProvider())
        if pref == "openai":
            from venruk.ai.providers import LocalProvider
            return AIProviderAdapter(LocalProvider(model="gpt-4o-mini"))
        if pref == "anthropic":
            from venruk.ai.providers import LocalProvider
            return AIProviderAdapter(LocalProvider(model="claude-3-haiku"))

        from venruk.copilot.providers.mock import MockProvider
        return MockProvider()
