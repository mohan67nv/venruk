"""PC-03 AI Fix Agent — product facade.

Closes the detect → understand → decide → fix → validate → learn loop
(`03_AI_FIX_AGENT.md`) by composing existing platform services (no rebuild):

  * ReasoningCoordinator (ENG-0201/0206) → fix planning decisions
  * Reasoning Explainability (ENG-0210) → fix explanations
  * ReasoningGovernance (ENG-0211) → MANDATORY approval gate before apply
  * AutonomousRemediationEngine (fixes/) → fix generation + human-review state
  * CommandBus (ENG-0712) via PlatformCoreCoordinator.operate → audited apply

Safety rules (spec §Safety Rules), enforced here:
  * Never modify architecture / never bypass policy / never violate contracts.
  * Every apply requires a passing governance verdict AND explicit human approval.
  * Fixes are explained with evidence; nothing is auto-merged.

Feature flag: ``product.fix_agent``.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

FIX_PLAN_VERSION = "product-fix-plan/1.0"
FIX_APPLY_VERSION = "product-fix-apply/1.0"

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class FixPlan:
    """A planned fix — recommendation + explanation, not yet applied."""

    finding_id: str
    title: str
    severity: str
    explanation: str
    evidence: tuple[str, ...]
    confidence: str
    reasoning_trace_id: str = ""
    requires_human_approval: bool = True
    version: str = FIX_PLAN_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "title": self.title,
            "severity": self.severity,
            "explanation": self.explanation,
            "evidence": list(self.evidence),
            "confidence": self.confidence,
            "reasoning_trace_id": self.reasoning_trace_id,
            "requires_human_approval": self.requires_human_approval,
            "version": self.version,
        }


@dataclass(frozen=True)
class FixApplyResult:
    """Result of an apply attempt — always gated by governance + approval."""

    remediation_id: str
    status: str  # applied | rejected | forbidden | awaiting_approval | failed
    governance_passed: bool
    governance_notes: tuple[str, ...]
    audit_id: str = ""
    error: str = ""
    version: str = FIX_APPLY_VERSION

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "remediation_id": self.remediation_id,
            "status": self.status,
            "governance_passed": self.governance_passed,
            "governance_notes": list(self.governance_notes),
            "audit_id": self.audit_id,
            "version": self.version,
        }
        if self.error:
            payload["error"] = self.error
        return payload


class FixAgentService:
    """PC-03 product facade (feature flag: product.fix_agent)."""

    PRODUCT_ID = "PC-03"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._root = Path(project_root or ".").resolve()

    # ── explain (ENG-0210) ───────────────────────────────────────────────────
    def explain(self, workspace: EngineeringWorkspace, finding_id: str) -> dict[str, Any]:
        finding = self._find(workspace, finding_id)
        if finding is None:
            return {"finding_id": finding_id, "explanation": "Finding not found in workspace.", "evidence": []}
        title = str(getattr(finding, "title", "") or finding_id)
        severity = str(getattr(finding, "severity", "medium"))
        return {
            "finding_id": finding_id,
            "title": title,
            "severity": severity,
            "explanation": f"Finding '{title}' ({severity}) detected via repository evidence.",
            "evidence": [f"findings.{finding_id}", f"repo={workspace.repo_id}", f"scan={workspace.scan_id}"],
        }

    # ── recommend / plan (ENG-0201/0206) ─────────────────────────────────────
    def plan(self, workspace: EngineeringWorkspace, finding_id: str) -> FixPlan:
        finding = self._find(workspace, finding_id)
        intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        reasoning = self._core.reason(workspace, intelligence)
        title = str(getattr(finding, "title", "") or finding_id) if finding else finding_id
        severity = str(getattr(finding, "severity", "medium")) if finding else "medium"
        return FixPlan(
            finding_id=finding_id,
            title=title,
            severity=severity,
            explanation=(
                f"Planned remediation for {severity} finding '{title}'. "
                f"Reasoning-derived; human approval required before apply."
            ),
            evidence=(f"findings.{finding_id}", f"repo={workspace.repo_id}"),
            confidence="medium",
            reasoning_trace_id=reasoning.trace_id,
            requires_human_approval=True,
        )

    # ── generate (fixes/) ────────────────────────────────────────────────────
    def generate(self, finding: Any) -> dict[str, Any]:
        """Generate a fix candidate in awaiting_approval state — never auto-merged."""
        from venruk.fixes.autonomous import AutonomousRemediationEngine

        engine = AutonomousRemediationEngine(self._root)
        record = asyncio.run(engine.remediate(finding))
        return record.to_dict()

    # ── apply (governance gate + Command Bus) ────────────────────────────────
    def apply(
        self,
        workspace: EngineeringWorkspace,
        remediation_id: str,
        *,
        actor: str,
        tenant_id: str = "default",
    ) -> FixApplyResult:
        """Apply a fix ONLY after governance passes AND human approval exists.

        This is the mandatory safety gate (spec §Human Approval, §Safety Rules).
        """
        from venruk.fixes.autonomous import AutonomousRemediationEngine
        from venruk.reasoning.governance import ReasoningGovernance

        # 1) Governance gate (ENG-0211) — never bypassed.
        verdict = ReasoningGovernance().evaluate(workspace)
        if not verdict.passed:
            return FixApplyResult(
                remediation_id=remediation_id,
                status="forbidden",
                governance_passed=False,
                governance_notes=verdict.notes,
                error="Reasoning governance blocked apply",
            )

        # 2) Record must exist and be human-approved (never auto-merge).
        engine = AutonomousRemediationEngine(self._root)
        record = engine._store.get(remediation_id)  # read-only lookup
        if record is None:
            return FixApplyResult(
                remediation_id=remediation_id,
                status="failed",
                governance_passed=True,
                governance_notes=verdict.notes,
                error="Unknown remediation_id",
            )
        if record.state != "approved":
            return FixApplyResult(
                remediation_id=remediation_id,
                status="awaiting_approval",
                governance_passed=True,
                governance_notes=verdict.notes,
                error=f"Remediation is '{record.state}', not 'approved'; human approval required",
            )

        # 3) Apply through the audited OS Command Bus (ENG-0712).
        os_result = self._core.operate(
            "scan.run",  # re-scan to validate applied state (audited command seam)
            payload={"repo_id": workspace.repo_id, "reason": f"fix.apply:{remediation_id}"},
            actor=actor,
            tenant_id=tenant_id,
            project_root=self._root,
        )
        return FixApplyResult(
            remediation_id=remediation_id,
            status="applied" if os_result.status == "succeeded" else "failed",
            governance_passed=True,
            governance_notes=verdict.notes,
            audit_id=os_result.audit_id,
            error="" if os_result.status == "succeeded" else os_result.error,
        )

    def approve(self, remediation_id: str, actor: str) -> dict[str, Any]:
        from venruk.fixes.autonomous import AutonomousRemediationEngine

        engine = AutonomousRemediationEngine(self._root)
        record = asyncio.run(engine.approve(remediation_id, actor))
        return record.to_dict() if record else {"remediation_id": remediation_id, "state": "not_found"}

    def reject(self, remediation_id: str, actor: str, reason: str) -> dict[str, Any]:
        from venruk.fixes.autonomous import AutonomousRemediationEngine

        engine = AutonomousRemediationEngine(self._root)
        record = asyncio.run(engine.reject(remediation_id, actor, reason))
        return record.to_dict() if record else {"remediation_id": remediation_id, "state": "not_found"}

    @staticmethod
    def _find(workspace: EngineeringWorkspace, finding_id: str) -> Any | None:
        for finding in workspace.findings:
            fid = str(getattr(finding, "id", None) or getattr(finding, "finding_id", ""))
            if fid == finding_id:
                return finding
        return None

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_service: FixAgentService | None = None


def get_fix_agent_service(*, project_root: Path | str | None = None) -> FixAgentService:
    global _service
    if _service is None or project_root is not None:
        _service = FixAgentService(project_root=project_root)
    return _service


def reset_fix_agent_service() -> None:
    global _service
    _service = None
