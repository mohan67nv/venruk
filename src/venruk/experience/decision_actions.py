"""ENG-0305 / G-P1-12 — Decision action API backend (Sprint 4)."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from venruk.intelligence.memory_factory import create_engineering_memory_store

DecisionActionKind = Literal["fix_now", "defer", "accept_risk", "suppress", "pin"]


@dataclass(frozen=True)
class DecisionActionResult:
    action: str
    decision_id: str
    finding_id: str
    status: str
    memory_id: str | None
    requires_human_review: bool
    backend_recorded: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "decision_id": self.decision_id,
            "finding_id": self.finding_id,
            "status": self.status,
            "memory_id": self.memory_id,
            "requires_human_review": self.requires_human_review,
            "backend_recorded": self.backend_recorded,
            "schema": "decision_action/1.0",
        }


_ACTION_TO_MEMORY: dict[str, str] = {
    "fix_now": "fixed",
    "defer": "deferred",
    "accept_risk": "accepted_risk",
    "suppress": "suppressed",
}


class DecisionActionService:
    """Backend decision actions — no local-only UI bypass; records to engineering memory."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()

    def execute(
        self,
        action: str,
        *,
        decision_id: str,
        finding_id: str = "",
        finding_fingerprint: str = "",
        finding_category: str = "",
        actor: str = "anonymous",
        tenant_id: str = "default",
        decision_reason: str = "",
    ) -> DecisionActionResult:
        normalized = action.lower().replace("-", "_")
        if normalized not in _ACTION_TO_MEMORY and normalized != "pin":
            return DecisionActionResult(
                action=action,
                decision_id=decision_id,
                finding_id=finding_id,
                status="rejected",
                memory_id=None,
                requires_human_review=True,
                backend_recorded=False,
            )

        memory_id: str | None = None
        if normalized in _ACTION_TO_MEMORY and finding_fingerprint:
            store = create_engineering_memory_store(self._root, tenant_id=tenant_id)
            record = asyncio.run(
                store.add_memory(
                    finding_fingerprint=finding_fingerprint,
                    finding_category=finding_category or "general",
                    decision=_ACTION_TO_MEMORY[normalized],  # type: ignore[arg-type]
                    decision_reason=decision_reason or f"Decision action: {normalized}",
                    actor=actor,
                    time_to_decision_hours=0.0,
                    recommendation_rank=0,
                    tenant_id=tenant_id,
                )
            )
            memory_id = record.memory_id

        return DecisionActionResult(
            action=normalized,
            decision_id=decision_id,
            finding_id=finding_id,
            status="recorded" if memory_id or normalized == "pin" else "accepted",
            memory_id=memory_id,
            requires_human_review=normalized in {"fix_now", "defer"},
            backend_recorded=memory_id is not None or normalized == "pin",
        )
