"""Gen5 Autonomous Engineering — governed actions with audit trail (Phase 4F)."""
from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from venruk.trust.ai_decision import AIDecisionRecord, record_ai_decision
from venruk.trust.audit import AuditEmitter, AuditEvent, FilesystemAuditSink


class ActionStatus(str, Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"


@dataclass
class ProposedAction:
    action_id: str
    action_type: str
    description: str
    evidence_refs: tuple[str, ...]
    status: ActionStatus = ActionStatus.PROPOSED
    tenant_id: str = "default"
    created_at: datetime | None = None
    executed_at: datetime | None = None
    outcome: dict[str, Any] = field(default_factory=dict)


class AutonomousEngine:
    """Governed autonomous actions — propose → approve → execute → audit."""

    ALLOWED_ACTION_TYPES = frozenset(
        {"policy_fix", "scan_schedule", "consolidation_ticket", "jira_ticket"}
    )

    def __init__(self, audit_log_path: Path | None = None) -> None:
        self._actions: dict[str, ProposedAction] = {}
        self._audit_path = audit_log_path or Path(".venruk/store/action_audit.jsonl")
        self._emitter = AuditEmitter(FilesystemAuditSink(self._audit_path))

    def propose(
        self,
        action_type: str,
        description: str,
        evidence: tuple[str, ...],
        *,
        tenant_id: str = "default",
    ) -> ProposedAction:
        if action_type not in self.ALLOWED_ACTION_TYPES:
            raise ValueError(f"Action type '{action_type}' not in allowed set")
        action = ProposedAction(
            action_id=str(uuid.uuid4()),
            action_type=action_type,
            description=description,
            evidence_refs=evidence,
            tenant_id=tenant_id,
            created_at=datetime.now(UTC),
        )
        self._actions[action.action_id] = action
        self._emitter.emit(
            AuditEvent(
                event_type="action.proposed",
                actor="autonomous_engine",
                resource_type="action",
                resource_id=action.action_id,
                tenant_id=tenant_id,
                metadata={"action_type": action_type},
            )
        )
        return action

    def approve(self, action: ProposedAction, *, approver: str = "human") -> ProposedAction:
        action.status = ActionStatus.APPROVED
        self._emitter.emit(
            AuditEvent(
                event_type="action.approved",
                actor=approver,
                resource_type="action",
                resource_id=action.action_id,
                tenant_id=action.tenant_id,
            )
        )
        return action

    def reject(self, action: ProposedAction, *, approver: str = "human") -> ProposedAction:
        action.status = ActionStatus.REJECTED
        self._emitter.emit(
            AuditEvent(
                event_type="action.rejected",
                actor=approver,
                resource_type="action",
                resource_id=action.action_id,
                tenant_id=action.tenant_id,
            )
        )
        return action

    def execute(
        self,
        action: ProposedAction,
        executor: Callable[[ProposedAction], dict[str, Any]],
        *,
        actor: str = "system",
    ) -> dict[str, Any]:
        if action.status != ActionStatus.APPROVED:
            raise PermissionError("Action requires human approval before execution")
        outcome = executor(action)
        action.status = ActionStatus.EXECUTED
        action.executed_at = datetime.now(UTC)
        action.outcome = outcome
        self._emitter.emit(
            AuditEvent(
                event_type="action.executed",
                actor=actor,
                resource_type="action",
                resource_id=action.action_id,
                tenant_id=action.tenant_id,
                metadata={"outcome_keys": list(outcome.keys())},
            )
        )
        record_ai_decision(
            AIDecisionRecord(
                actor=actor,
                model_provider="autonomous_engine",
                query=action.description,
                has_evidence=bool(action.evidence_refs),
                citation_count=len(action.evidence_refs),
                metadata={"action_id": action.action_id, "action_type": action.action_type},
            )
        )
        return outcome

    def list_actions(self, tenant_id: str | None = None) -> list[ProposedAction]:
        if tenant_id is None:
            return list(self._actions.values())
        return [a for a in self._actions.values() if a.tenant_id == tenant_id]

    def export_audit_tail(self, n: int = 20) -> list[dict[str, Any]]:
        if not self._audit_path.exists():
            return []
        lines = self._audit_path.read_text().strip().splitlines()
        return [json.loads(line) for line in lines[-n:]]
