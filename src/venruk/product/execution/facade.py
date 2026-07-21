"""EngineeringExecutionService — EEP product facade (E1/E2).

Pattern: ``product/fix_agent/facade.py`` (PC-03). Consumes VPAS through
``PlatformCoreCoordinator`` delegation seams only (§3 build-order law):

  * ENG-0003 WorkspaceService  → workspace binding (ADR-012 seam)
  * ENG-0100 derive_intelligence → IntelligenceBundle
  * ENG-0005 snapshot pinning  → session immutability guarantee

Feature flag: ``product.execution`` (whole program, §22).
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.product.execution.ci_recovery import CiRecoveryRuntime
from venruk.product.execution.learning import ExecutionLearningRuntime
from venruk.product.execution.confidence import ExecutionConfidenceEngine
from venruk.product.execution.fix_planner import FixPlanner
from venruk.product.execution.git_runtime import GitApplyResult, GitRuntime
from venruk.product.execution.impact import ImpactAnalysisService
from venruk.product.execution.models import (
    EngineeringOutcome,
    EngineeringSession,
    ImpactAnalysis,
    PatchCandidate,
)
from venruk.product.execution.patch_generator import PatchCandidateGenerator
from venruk.product.execution.patch_ranking import CandidateRanker
from venruk.product.execution.root_cause import RootCauseService
from venruk.product.execution.session import SessionRuntime, SessionStore
from venruk.product.execution.validation import ExecutionValidationRuntime

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.workspace.models import EngineeringWorkspace


class EngineeringExecutionService:
    """EEP product facade (feature flag: product.execution)."""

    PRODUCT_ID = "PC-06"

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
        self._store = SessionStore(self._root)
        self._sessions = SessionRuntime(self._store)
        self._root_causes = RootCauseService()
        self._impact = ImpactAnalysisService()
        self._planner = FixPlanner()
        self._ranker = CandidateRanker()
        self._validator = ExecutionValidationRuntime(self._root)
        self._confidence = ExecutionConfidenceEngine()
        self._git = GitRuntime(self._root)
        self._ci_recovery = CiRecoveryRuntime(self._root)
        self._learning = ExecutionLearningRuntime(self._root)

    def _score_confidence(
        self,
        candidate: PatchCandidate,
        validation: ValidationResult,
        *,
        root_cause_confidence: float = 0.0,
    ) -> Any:
        """Score with OLP calibration factor when product.learning.calibration is ON."""
        from venruk.product.learning.calibration import resolve_calibration_factor

        factor = resolve_calibration_factor(
            self._root, organization="default"
        )
        if factor == 1.0:
            return self._confidence.score(
                candidate, validation, root_cause_confidence=root_cause_confidence
            )
        calibrated = ExecutionConfidenceEngine(calibration_factor=factor)
        return calibrated.score(
            candidate, validation, root_cause_confidence=root_cause_confidence
        )

    # ── Session lifecycle (E1) ────────────────────────────────────────────────

    def open_session(
        self,
        *,
        repository: str,
        commit_sha: str = "",
        branch: str = "",
        organization: str = "default",
        user: str = "anonymous",
        trigger: str = "cli",
        workspace: EngineeringWorkspace | None = None,
    ) -> EngineeringSession:
        session = self._sessions.open(
            repository=repository,
            commit_sha=commit_sha,
            branch=branch,
            organization=organization,
            user=user,
            trigger=trigger,
        )
        if workspace is not None:
            session = self._sessions.bind_snapshot(session, workspace.snapshot_id)
        return session

    def get_session(self, session_id: str) -> EngineeringSession | None:
        return self._store.get(session_id)

    def list_session_ids(self) -> list[str]:
        return self._store.list_ids()

    def close_session(
        self,
        session_id: str,
        *,
        final_outcome: str = "deferred",
        patch_id: str = "",
        pr_url: str = "",
        confidence_predicted: float = 0.0,
        confidence_actual: float = 0.0,
    ) -> tuple[EngineeringSession, EngineeringOutcome]:
        """Close a session recording its Engineering Outcome (program section 7.12-13).

        No failure path may skip the outcome record (§18).
        """
        session = self._require_session(session_id)
        outcome = EngineeringOutcome.build(
            session_id=session_id,
            final_outcome=final_outcome,
            patch_id=patch_id,
            pr_url=pr_url,
            confidence_predicted=confidence_predicted,
            confidence_actual=confidence_actual,
        )
        outcome = self._learning.record(
            outcome,
            session,
            organization=session.organization,
            actor=session.user,
        )
        session = self._sessions.close(session, outcome_id=outcome.outcome_id)
        from venruk.platform.intel_b2 import build_attribution_envelope

        attribution = build_attribution_envelope(
            actor_type="human" if session.user not in ("system", "anonymous") else "system",
            actor_id=(
                f"user:{session.user}"
                if session.user not in ("system", "anonymous")
                else "system:venruk"
            ),
            task_ref=session_id,
            trigger="manual",
            tenant_id=session.organization,
            repo_id=session.repository,
        )
        self._store.append_event(
            "execution.outcome.recorded",
            {
                "outcome_id": outcome.outcome_id,
                "session_id": session_id,
                "final_outcome": final_outcome,
                "confidence_accuracy": round(
                    1.0 - abs(confidence_predicted - confidence_actual), 4
                ),
                "organization": session.organization,
            },
            attribution=attribution,
        )
        return session, outcome

    def list_outcomes(self, *, organization: str | None = None) -> list[dict[str, Any]]:
        """Outcome history (org-scoped) for Program 14 seam verification."""
        return self._learning.list_outcomes(organization=organization)

    def fail_session(self, session_id: str, *, reason: str = "") -> EngineeringSession:
        session = self._require_session(session_id)
        return self._sessions.close(session, failed=True)

    # ── Diagnosis (E2) ────────────────────────────────────────────────────────

    def plan_session(
        self,
        session_id: str,
        workspace: EngineeringWorkspace,
    ) -> dict[str, Any]:
        """Run diagnosis: workspace → intelligence → Root Causes → impact (7.3-7.5)."""
        session = self._require_session(session_id)
        if session.status == "open":
            session = self._sessions.transition(session, "analyzing")
        if not session.workspace_snapshot_id:
            session = self._sessions.bind_snapshot(session, workspace.snapshot_id)

        intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        knowledge_graph = getattr(intelligence, "knowledge_graph", None)

        root_causes = self._root_causes.identify(session_id, tuple(workspace.findings))
        impacts: list[ImpactAnalysis] = [
            self._impact.analyze(
                rc,
                findings=tuple(workspace.findings),
                knowledge_graph=knowledge_graph,
            )
            for rc in root_causes
        ]

        for rc in root_causes:
            self._store.append_event(
                "execution.root_cause.identified",
                {
                    "session_id": session_id,
                    "root_cause_id": rc.root_cause_id,
                    "finding_count": len(rc.folded_finding_ids),
                    "confidence": rc.confidence,
                    "organization": session.organization,
                },
            )

        if session.status == "analyzing":
            session = self._sessions.transition(
                session, "planning", detail={"root_causes": len(root_causes)}
            )

        # ── Fix planning (E3, §7.6) ───────────────────────────────────────────
        impact_map = {im.root_cause_id: im for im in impacts}
        fix_plans = self._planner.plan_all(root_causes, impact_map)
        for plan in fix_plans:
            self._store.append_event(
                "execution.plan.created",
                {
                    "session_id": session_id,
                    "fix_plan_id": plan.fix_plan_id,
                    "strategy": plan.repair_strategy,
                    "risk": plan.risk,
                    "organization": session.organization,
                },
            )

        return {
            "session": session.to_dict(),
            "root_causes": [rc.to_dict() for rc in root_causes],
            "impacts": [im.to_dict() for im in impacts],
            "fix_plans": [plan.to_dict() for plan in fix_plans],
        }

    # ── Generation (E3) ───────────────────────────────────────────────────────

    def generate_patches(
        self,
        session_id: str,
        workspace: EngineeringWorkspace,
        *,
        max_candidates: int = 5,
        use_model_router: bool = True,
    ) -> dict[str, Any]:
        """Generate ranked Patch Candidates for every Fix Plan (§7.7).

        LLM candidates route exclusively through ModelRouter (ENG-0111);
        deterministic FixEngine-derived diffs are used when present.
        Provider outage degrades to deterministic-only (§18).
        """
        session = self._require_session(session_id)
        if session.status in ("open",):
            # Diagnosis not run yet — run it now so plans exist.
            self.plan_session(session_id, workspace)
            session = self._require_session(session_id)
        if session.status == "planning":
            session = self._sessions.transition(session, "patching")

        root_causes = self._root_causes.identify(session_id, tuple(workspace.findings))
        impacts = {
            rc.root_cause_id: self._impact.analyze(rc, findings=tuple(workspace.findings))
            for rc in root_causes
        }
        fix_plans = self._planner.plan_all(root_causes, impacts)

        router = None
        if use_model_router:
            from venruk.ai.router import ModelRouter

            router = ModelRouter(self._root, tenant_id=session.organization)
        generator = PatchCandidateGenerator(
            self._root, model_router=router, max_candidates=max_candidates
        )

        findings_by_rc: dict[str, list[Any]] = {}
        finding_index = {
            str(getattr(f, "id", None) or getattr(f, "finding_id", "")): f
            for f in workspace.findings
        }
        for rc in root_causes:
            findings_by_rc[rc.root_cause_id] = [
                finding_index[fid] for fid in rc.folded_finding_ids if fid in finding_index
            ]

        all_candidates: dict[str, list[dict[str, Any]]] = {}
        for plan in fix_plans:
            raw = generator.generate(plan, findings_by_rc.get(plan.root_cause_id, []))
            ranked = self._ranker.rank(raw)
            for candidate in ranked:
                self._store.append_event(
                    "execution.patch.generated",
                    {
                        "session_id": session_id,
                        "patch_id": candidate.patch_id,
                        "candidate_rank": candidate.rank,
                        "confidence": candidate.generation_confidence,
                        "organization": session.organization,
                    },
                )
            all_candidates[plan.fix_plan_id] = [c.to_dict() for c in ranked]

        return {
            "session": session.to_dict(),
            "fix_plans": [plan.to_dict() for plan in fix_plans],
            "patch_candidates": all_candidates,
        }

    # ── Validation + Confidence (E4) ─────────────────────────────────────────

    def validate_patch(
        self,
        session_id: str,
        candidate: PatchCandidate,
        finding: Any,
        *,
        root_cause_confidence: float = 0.0,
    ) -> dict[str, Any]:
        """Run validation matrix + confidence scoring for one candidate (7.8-7.9)."""
        session = self._require_session(session_id)
        if session.status == "planning":
            session = self._sessions.transition(session, "patching")
        if session.status == "patching":
            session = self._sessions.transition(session, "validating")

        validation = self._validator.validate(candidate, finding)
        confidence = self._score_confidence(
            candidate, validation, root_cause_confidence=root_cause_confidence
        )

        self._store.append_event(
            "execution.patch.validated",
            {
                "session_id": session_id,
                "patch_id": candidate.patch_id,
                "verdicts": {
                    "compile": validation.compile,
                    "tests": validation.tests,
                    "security": validation.security,
                    "arch": validation.architecture,
                    "bench": validation.benchmarks,
                    "regression": validation.regression,
                },
                "passed": validation.passed,
                "recommended_action": confidence.recommended_action,
                "organization": session.organization,
            },
        )
        return {
            "session": session.to_dict(),
            "validation": validation.to_dict(),
            "confidence": confidence.to_dict(),
        }

    def validate_session_patches(
        self,
        session_id: str,
        workspace: EngineeringWorkspace,
        *,
        candidates_by_plan: dict[str, list[PatchCandidate]] | None = None,
    ) -> dict[str, Any]:
        """Validate all generated candidates for a session (batch E4 path)."""
        if candidates_by_plan is None:
            gen = self.generate_patches(session_id, workspace, use_model_router=False)
            candidates_by_plan = {}
            for plan_id, cands in gen["patch_candidates"].items():
                candidates_by_plan[plan_id] = [
                    PatchCandidate(
                        patch_id=c["patch_id"],
                        fix_plan_id=c["fix_plan_id"],
                        rank=c["rank"],
                        diff=c["diff"],
                        complexity=c.get("complexity", "low"),
                        performance_impact=c.get("performance_impact", "neutral"),
                        architecture_impact=c.get("architecture_impact", "none"),
                        security_impact=c.get("security_impact", "neutral"),
                        generation_confidence=c.get("generation_confidence", 0.0),
                    )
                    for c in cands
                ]

        root_causes = self._root_causes.identify(session_id, tuple(workspace.findings))
        rc_confidence = root_causes[0].confidence if root_causes else 0.0
        finding_index = {
            str(getattr(f, "id", None) or getattr(f, "finding_id", "")): f
            for f in workspace.findings
        }
        first_finding = next(iter(finding_index.values()), None)

        results: dict[str, list[dict[str, Any]]] = {}
        for plan_id, candidates in candidates_by_plan.items():
            plan_results = []
            for candidate in candidates:
                finding = first_finding
                if finding is None:
                    continue
                plan_results.append(
                    self.validate_patch(
                        session_id,
                        candidate,
                        finding,
                        root_cause_confidence=rc_confidence,
                    )
                )
            results[plan_id] = plan_results

        session = self._require_session(session_id)
        return {
            "session": session.to_dict(),
            "validations": results,
        }

    # ── Git Runtime (E5) ───────────────────────────────────────────────────────

    def apply_patch(
        self,
        session_id: str,
        workspace: EngineeringWorkspace,
        candidate: PatchCandidate,
        finding: Any,
        *,
        actor: str = "anonymous",
        remediation_id: str | None = None,
    ) -> dict[str, Any]:
        """Policy-gated apply: validate → confidence → Git Runtime (program 7.10)."""
        from venruk.product.feature_flags import is_product_enabled
        from venruk.reasoning.governance import ReasoningGovernance

        session = self._require_session(session_id)
        verdict = ReasoningGovernance().evaluate(workspace)
        if not verdict.passed:
            return {
                "session": session.to_dict(),
                "apply_result": GitApplyResult(
                    status="forbidden",
                    error="Reasoning governance blocked apply",
                ).to_dict(),
                "governance_passed": False,
            }

        validation = self._validator.validate(candidate, finding)
        root_causes = self._root_causes.identify(session_id, tuple(workspace.findings))
        rc_conf = root_causes[0].confidence if root_causes else 0.0
        confidence = self._score_confidence(
            candidate, validation, root_cause_confidence=rc_conf
        )

        auto_apply = is_product_enabled("product.execution.auto_apply")
        result = self._git.apply(
            candidate,
            finding,
            validation,
            confidence,
            actor=actor,
            auto_apply_enabled=auto_apply,
            remediation_id=remediation_id,
        )

        if result.status == "awaiting_approval":
            if session.status == "validating":
                session = self._sessions.transition(session, "awaiting_approval")
        elif result.status in ("applied", "pr_created", "auto_applied"):
            if session.status in ("validating", "awaiting_approval"):
                session = self._sessions.transition(session, "applying")
            self._store.append_event(
                "execution.patch.applied",
                {
                    "session_id": session_id,
                    "patch_id": candidate.patch_id,
                    "branch": result.branch,
                    "pr_url": result.pr_url,
                    "auto_applied": result.status == "auto_applied",
                    "organization": session.organization,
                },
            )
            session = self._sessions.transition(session, "ci_watch")

        return {
            "session": session.to_dict(),
            "validation": validation.to_dict(),
            "confidence": confidence.to_dict(),
            "apply_result": result.to_dict(),
            "governance_passed": True,
            "auto_apply_used": auto_apply and confidence.recommended_action == "auto_apply",
        }

    # ── CI Recovery (E7) ───────────────────────────────────────────────────────

    def recover_ci(
        self,
        session_id: str,
        workspace: EngineeringWorkspace,
    ) -> dict[str, Any]:
        """CI-failure repair loop (program 7.11, max 3 attempts)."""
        from venruk.product.feature_flags import is_product_enabled

        session = self._require_session(session_id)
        ci_enabled = is_product_enabled("product.execution.ci_recovery")

        def _retry(sid: str, attempt_n: int) -> None:
            self._store.append_event(
                "execution.ci.recovery_attempted",
                {
                    "session_id": sid,
                    "attempt_n": attempt_n,
                    "organization": session.organization,
                },
            )
            if session.status == "ci_watch":
                self._sessions.transition(
                    self._require_session(sid), "patching", detail={"attempt": attempt_n}
                )
            self.generate_patches(sid, workspace, use_model_router=False)

        scan_result = self._ci_recovery.run_scan()
        recovery = self._ci_recovery.recover(
            session_id,
            scan_result,
            retry_callback=_retry,
            ci_recovery_enabled=ci_enabled,
        )

        session = self._require_session(session_id)
        if recovery.status == "recovered" and session.status == "ci_watch":
            session = self._sessions.transition(session, "closed", detail={"ci": "passed"})
        elif recovery.status == "max_attempts_exceeded":
            session = self._sessions.close(session, failed=True)

        return {
            "session": session.to_dict(),
            "recovery": recovery.to_dict(),
        }

    # ── Internals ─────────────────────────────────────────────────────────────

    def _require_session(self, session_id: str) -> EngineeringSession:
        session = self._store.get(session_id)
        if session is None:
            raise KeyError(f"Unknown execution session: {session_id}")
        return session

    @property
    def session_store(self) -> SessionStore:
        return self._store

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_service: EngineeringExecutionService | None = None


def get_execution_service(
    *, project_root: Path | str | None = None
) -> EngineeringExecutionService:
    global _service
    if _service is None or project_root is not None:
        _service = EngineeringExecutionService(project_root=project_root)
    return _service


def reset_execution_service() -> None:
    global _service
    _service = None
