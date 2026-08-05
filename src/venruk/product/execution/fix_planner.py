"""Fix Planner (E3) — emits a FixPlan per Root Cause.

Owner of the FixPlan primitive (audit: ENG-0206 emits decisions, not repair
strategies). Composes ENG-0206 Decision Intelligence ordering semantics
(severity x confidence x blast radius) deterministically; the ENG-0209
Recommendation Engine remains the upstream source of repair candidates.

Strategies are restricted to the configured allowlist
(program section 21: dependency_upgrade, config_fix, lint_fix, security_patch).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from venruk.product.execution.models import FixPlan

if TYPE_CHECKING:
    from venruk.product.execution.models import ImpactAnalysis, RootCause

DEFAULT_ALLOWED_STRATEGIES: tuple[str, ...] = (
    "dependency_upgrade",
    "config_fix",
    "lint_fix",
    "security_patch",
)

_CATEGORY_STRATEGY: dict[str, str] = {
    "security": "security_patch",
    "secret": "security_patch",
    "dependency": "dependency_upgrade",
    "supply_chain": "dependency_upgrade",
    "configuration": "config_fix",
    "docker": "config_fix",
    "kubernetes": "config_fix",
    "iac": "config_fix",
    "quality": "lint_fix",
    "performance": "lint_fix",
    "architecture": "lint_fix",
    "compliance": "config_fix",
}

_SEVERITY_PRIORITY: dict[str, str] = {
    "critical": "critical",
    "high": "high",
    "medium": "medium",
    "low": "low",
    "info": "low",
}


class FixPlanner:
    """Deterministic FixPlan emission over diagnosed Root Causes."""

    def __init__(self, allowed_strategies: tuple[str, ...] = DEFAULT_ALLOWED_STRATEGIES) -> None:
        self._allowed = tuple(allowed_strategies)

    def plan(
        self,
        root_cause: RootCause,
        impact: ImpactAnalysis | None = None,
    ) -> FixPlan | None:
        """Return a FixPlan, or None when no allowed strategy applies."""
        strategy = _CATEGORY_STRATEGY.get(root_cause.category, "lint_fix")
        if strategy not in self._allowed:
            return None

        risk = self._risk(root_cause, impact)
        affected = impact.affected_components if impact else ()
        return FixPlan.build(
            root_cause_id=root_cause.root_cause_id,
            repair_strategy=strategy,
            priority=_SEVERITY_PRIORITY.get(root_cause.severity, "medium"),
            affected_components=affected,
            risk=risk,
            expected_outcome=(
                f"Resolve {len(root_cause.folded_finding_ids)} finding(s) "
                f"folded into '{root_cause.title}' via {strategy}."
            ),
        )

    def plan_all(
        self,
        root_causes: list[RootCause],
        impacts: dict[str, ImpactAnalysis] | None = None,
    ) -> list[FixPlan]:
        """Plan every eligible Root Cause, highest priority first (ENG-0206 order)."""
        impacts = impacts or {}
        plans = [
            plan
            for rc in root_causes
            if (plan := self.plan(rc, impacts.get(rc.root_cause_id))) is not None
        ]
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        plans.sort(key=lambda p: (priority_order.get(p.priority, 4), p.fix_plan_id))
        return plans

    @staticmethod
    def _risk(root_cause: RootCause, impact: ImpactAnalysis | None) -> str:
        blast = impact.blast_radius_score if impact else 0.0
        if root_cause.severity == "critical" or blast >= 0.5:
            return "high"
        if root_cause.severity == "high" or blast >= 0.2:
            return "medium"
        return "low"
