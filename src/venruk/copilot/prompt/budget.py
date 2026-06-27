"""Token budget allocation for prompt assembly."""
from __future__ import annotations

from dataclasses import dataclass

from venruk.copilot.planner.models import TokenAllocation


@dataclass(frozen=True)
class TokenBudget:
    """Prompt-layer token budget derived from planner allocation."""

    total: int
    system: int
    history: int
    context: int
    response_reserve: int

    @classmethod
    def from_allocation(cls, allocation: TokenAllocation) -> "TokenBudget":
        context = (
            allocation.repository_tokens
            + allocation.organization_tokens
            + allocation.learning_tokens
        )
        return cls(
            total=allocation.model_limit,
            system=allocation.system_tokens,
            history=allocation.history_tokens,
            context=context,
            response_reserve=allocation.response_reserve,
        )
