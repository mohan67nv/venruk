"""Execution metrics types (GA-10 Part 9)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class ExecutionMetrics:
    token_usage: TokenUsage = field(default_factory=TokenUsage)
    cost_usd: float | None = None
