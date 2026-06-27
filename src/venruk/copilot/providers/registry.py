"""ProviderRegistry."""
from __future__ import annotations

from venruk.copilot.providers.base import ModelProvider, ProviderCapabilities


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, ModelProvider] = {}

    def register(self, provider: ModelProvider) -> None:
        caps = provider.capabilities()
        self._providers[caps.provider_id] = provider

    def get(self, provider_id: str) -> ModelProvider:
        if provider_id not in self._providers:
            raise KeyError(f"Unknown provider: {provider_id}")
        return self._providers[provider_id]

    def discover(self) -> tuple[ProviderCapabilities, ...]:
        return tuple(p.capabilities() for p in self._providers.values())

    def has(self, provider_id: str) -> bool:
        return provider_id in self._providers
