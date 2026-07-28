"""ENG-0211 — Reasoning Governance — approval gates (Sprint 3)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class GovernanceVerdict:
    passed: bool
    notes: tuple[str, ...] = ()
    blocked_count: int = 0
    approval_required_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "notes": list(self.notes),
            "blocked_count": self.blocked_count,
            "approval_required_count": self.approval_required_count,
        }


class ReasoningGovernance:
    """
    Approval gates for autonomous recommendations.

    Integrates workspace health/policy signals — does not bypass human review.
    """

    def evaluate(self, workspace: Any) -> GovernanceVerdict:
        health = getattr(workspace, "health", None)
        blocked = int(getattr(health, "blocked_recommendations", 0) or 0)
        approval = int(getattr(health, "approval_required", 0) or 0)
        notes: list[str] = []
        if blocked > 0:
            notes.append(f"{blocked} recommendation(s) blocked by policy")
        if approval > 0:
            notes.append(f"{approval} recommendation(s) require human approval")
        passed = blocked == 0 or approval > 0
        return GovernanceVerdict(
            passed=passed,
            notes=tuple(notes),
            blocked_count=blocked,
            approval_required_count=approval,
        )
