"""ModelProvider abstraction (GA-10 v2.0)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ModelResponse:
    text: str
    citations: tuple[str, ...] = ()
    token_usage: int = 0
    model_name: str = ""


@dataclass(frozen=True)
class ProviderCapabilities:
    provider_id: str
    max_context: int
    supports_streaming: bool
    cost_per_1k_tokens: float = 0.0
    offline: bool = False


class ModelProvider(ABC):
    @abstractmethod
    def complete(self, prompt: str, context: Any) -> ModelResponse:
        ...

    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        ...

    def supports_streaming(self) -> bool:
        return self.capabilities().supports_streaming

    def model_name(self) -> str:
        return self.capabilities().provider_id

    def stream(self, prompt: str, context: Any):
        """Optional streaming — default yields full response as single chunk."""
        yield self.complete(prompt, context).text
