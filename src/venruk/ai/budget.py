"""P6-15 — Enterprise AI budget enforcement for ModelRouter."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from venruk.ai.router import AIUsageTracker


class AIBudgetExceededError(PermissionError):
    """Raised when tenant exceeds monthly AI token budget."""


@dataclass(frozen=True)
class TenantAIBudget:
    tenant_id: str
    monthly_token_cap: int
    tier: str = "enterprise"

    def to_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": self.tenant_id,
            "monthly_token_cap": self.monthly_token_cap,
            "tier": self.tier,
        }


# Default Enterprise cap per FINAL_VENRUK_2031 P6-15.
DEFAULT_ENTERPRISE_MONTHLY_TOKEN_CAP = 500_000


class TenantAIBudgetEnforcer:
    """Enforce per-tenant ModelRouter token caps from AIUsageTracker ledger."""

    def __init__(
        self,
        project_root: str | Any,
        budget: TenantAIBudget,
    ) -> None:
        from pathlib import Path

        self._budget = budget
        self._tracker = AIUsageTracker(Path(project_root))

    def tokens_used(self) -> int:
        records, _ = self._tracker.list_recent(tenant_id=self._budget.tenant_id, limit=10_000)
        month_prefix = datetime.now(UTC).strftime("%Y-%m")
        return sum(
            record.tokens_used
            for record in records
            if record.timestamp.startswith(month_prefix)
        )

    def budget_status(self) -> dict[str, Any]:
        used = self.tokens_used()
        cap = self._budget.monthly_token_cap
        remaining = max(0, cap - used)
        return {
            "tenant_id": self._budget.tenant_id,
            "monthly_token_cap": cap,
            "tokens_used": used,
            "tokens_remaining": remaining,
            "utilization_pct": round((used / cap) * 100, 2) if cap else 0.0,
            "within_budget": used < cap,
        }

    def assert_within_budget(self, *, additional_tokens: int = 0) -> None:
        status = self.budget_status()
        if status["tokens_used"] + additional_tokens > self._budget.monthly_token_cap:
            raise AIBudgetExceededError(
                f"Tenant {self._budget.tenant_id} exceeded monthly AI token cap "
                f"({status['tokens_used']}/{self._budget.monthly_token_cap})"
            )

    @classmethod
    def enterprise_default(cls, project_root: str | Any, tenant_id: str) -> TenantAIBudgetEnforcer:
        return cls(
            project_root,
            TenantAIBudget(
                tenant_id=tenant_id,
                monthly_token_cap=DEFAULT_ENTERPRISE_MONTHLY_TOKEN_CAP,
                tier="enterprise",
            ),
        )
