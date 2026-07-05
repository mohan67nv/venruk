"""ENG-0705 — Agent Runtime with Reasoning Governance gates (Sprint 6)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.autonomous.engine import AutonomousEngine, ProposedAction
from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.reasoning.governance import ReasoningGovernance
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class AgentProposeResult:
    action_id: str
    action_type: str
    status: str
    governance_passed: bool
    requires_approval: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "action_id": self.action_id,
            "action_type": self.action_type,
            "status": self.status,
            "governance_passed": self.governance_passed,
            "requires_approval": self.requires_approval,
            "schema": "agent_propose/1.0",
        }


class AgentRuntime:
    """Wraps AutonomousEngine — proposals always require human approval."""

    def __init__(
        self,
        *,
        engine: AutonomousEngine | None = None,
        governance: ReasoningGovernance | None = None,
        feature_flags: FeatureFlagsRuntime | None = None,
    ) -> None:
        self._engine = engine or AutonomousEngine()
        self._governance = governance or ReasoningGovernance()
        self._flags = feature_flags or FeatureFlagsRuntime()

    def propose(
        self,
        action_type: str,
        description: str,
        evidence: tuple[str, ...],
        *,
        workspace: EngineeringWorkspace | None = None,
        tenant_id: str = "default",
    ) -> AgentProposeResult:
        if not self._flags.is_enabled("autonomous_execution"):
            raise PermissionError("autonomous_execution feature flag is disabled")
        self._flags.assert_path_allowed("venruk.autonomous.engine")

        gov = self._governance.evaluate(workspace) if workspace is not None else None
        governance_passed = gov.passed if gov is not None else True

        action: ProposedAction = self._engine.propose(
            action_type,
            description,
            evidence,
            tenant_id=tenant_id,
        )
        return AgentProposeResult(
            action_id=action.action_id,
            action_type=action.action_type,
            status=action.status.value,
            governance_passed=governance_passed,
            requires_approval=True,
        )
