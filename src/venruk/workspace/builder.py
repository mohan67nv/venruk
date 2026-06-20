"""Build EngineeringWorkspace from composed intelligence results."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.core.config import load_config
from venruk.core.models import ScanMode, ScanResult
from venruk.governance.models import GovernanceAnalysisPayload
from venruk.governance.bridge import governance_citations_for_copilot
from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformScope,
    PlatformVersion,
    generate_id,
)
from venruk.scanners.rulepack.registry import get_rulepack_registry
from venruk.utils.logger import get_logger
from venruk.workspace.fleet import build_fleet_statistics, build_portfolio_snapshot
from venruk.workspace.models import (
    WORKSPACE_API_VERSION,
    CopilotContextSnapshot,
    EngineeringWorkspace,
    HealthSnapshot,
    LearningSnapshot,
    RepositorySummary,
    RuntimeStatus,
    WorkspaceSubdocument,
    WorkspaceSubdocuments,
    build_workspace_id,
)
from venruk.workflow.models import Review

logger = get_logger(__name__)


class WorkspaceBuilder:
    """Compose workspace snapshots — no intelligence execution."""

    def from_run_result(
        self,
        run_result: Any,
        *,
        project_root: Path | None = None,
    ) -> EngineeringWorkspace:
        scan = run_result.scan_result
        if scan is None:
            raise ValueError("Workspace requires scan_result")

        repo_id = scan.project_name or (
            str(project_root.name) if project_root else "unknown"
        )
        review = getattr(run_result, "review_result", None)
        governance = getattr(run_result, "governance_result", None)
        specialist = getattr(run_result, "specialist_result", None)

        return self._assemble(
            scan,
            review=review,
            governance_result=governance,
            specialist_result=specialist,
            repo_id=repo_id,
            project_root=project_root,
        )

    def from_pipeline(
        self,
        project_root: Path,
        *,
        persist: bool = False,
    ) -> EngineeringWorkspace:
        """Build workspace via scan → specialist → governance → review (composition).

        Deprecated for production — prefer ``WorkspaceService.build()`` (ADR-012).
        """
        import warnings

        warnings.warn(
            "WorkspaceBuilder.from_pipeline() is for tests/benchmarks only; "
            "use WorkspaceService.build() in production surfaces.",
            DeprecationWarning,
            stacklevel=2,
        )
        from venruk.app.scan_service import ScanService
        from venruk.governance.pipeline import GovernancePipeline
        from venruk.specialists.pipeline import SpecialistAnalysisPipeline
        from venruk.workflow.engine import ReviewEngine

        root = project_root.resolve()
        scan = ScanService(root_path=root).scan(
            scan_mode=ScanMode.QUICK, persist=persist
        )
        spec = SpecialistAnalysisPipeline().run(
            scan, repo_id=scan.project_name or root.name, root_path=str(root)
        )
        gov = GovernancePipeline().run(spec)
        review = ReviewEngine().create_review(scan, gov, repo_id=scan.project_name or root.name)
        return self._assemble(
            scan,
            review=review,
            governance_result=gov,
            specialist_result=spec,
            repo_id=scan.project_name or root.name,
            project_root=root,
        )

    def _assemble(
        self,
        scan: ScanResult,
        *,
        review: Review | None,
        governance_result: Any | None,
        specialist_result: Any | None,
        repo_id: str,
        project_root: Path | None,
    ) -> EngineeringWorkspace:
        findings = tuple(scan.findings or [])
        recommendations: tuple = ()
        policy_results: tuple = ()
        blocked = 0
        approval = 0

        gov_payload = None
        if governance_result is not None:
            payload = getattr(governance_result, "payload", None)
            if isinstance(payload, GovernanceAnalysisPayload):
                gov_payload = payload
                recommendations = payload.recommendations
                blocked = payload.blocked_count
                approval = payload.approval_required_count
                policy_results = tuple(
                    pr for gov in recommendations for pr in gov.policy_results
                )

        grade = scan.scores.grade.value if scan.scores else "N/A"
        overall = scan.scores.overall_score if scan.scores else 0.0

        repo_summary = RepositorySummary(
            repo_id=repo_id,
            scan_id=scan.scan_id or "",
            finding_count=len(findings),
            critical_count=scan.critical_count,
            high_count=scan.high_count,
            grade=grade,
            overall_score=overall,
        )

        risk_class = review.risk_summary.risk_classification if review else "unknown"
        status = review.status.value if review else "unknown"
        health = HealthSnapshot(
            status=status,
            risk_classification=risk_class,
            blocked_recommendations=blocked,
            approval_required=approval,
        )

        portfolio = None
        fleet = None
        learning = None
        org_id = "default"
        if project_root is not None:
            cfg = load_config(project_root)
            org_id = cfg.deployment.organization_id or "default"
            portfolio = build_portfolio_snapshot(project_root, org_id, overall_score=overall)
            fleet = build_fleet_statistics(
                project_root,
                recommendation_count=len(recommendations),
                blocked_count=blocked,
                specialist_runs=1 if specialist_result else 0,
                policy_evaluations=len(policy_results),
            )

        citations = (
            governance_citations_for_copilot(governance_result)
            if governance_result is not None
            else []
        )
        copilot = CopilotContextSnapshot(
            scan_id=scan.scan_id or "",
            citation_count=len(citations),
            has_review=review is not None,
            review_id=review.review_id if review else None,
        )

        learning = LearningSnapshot(
            outcome_count=len(recommendations),
            governed_outcomes=blocked + approval,
            organization_id=org_id,
        )

        runtime = RuntimeStatus(
            last_sync_at=datetime.now(UTC),
            cache_valid=True,
            pending_refresh=False,
            event_count=0,
        )

        workspace_id = build_workspace_id(scan.scan_id or "", repo_id)
        content_hash = generate_id(
            "workspace-content",
            workspace_id,
            str(len(findings)),
            str(len(recommendations)),
        )

        snapshot_id = generate_id("snapshot-pending", workspace_id, content_hash)

        try:
            reg = get_rulepack_registry()
            rule_pack_count = len(reg.pack_ids)
        except Exception:
            rule_pack_count = 0

        subdocuments = WorkspaceSubdocuments(
            review=WorkspaceSubdocument(
                schema_id="review.v1",
                payload={
                    "review_id": review.review_id if review else None,
                    "status": review.status.value if review else None,
                    "risk_classification": risk_class,
                },
            )
            if review
            else None,
            runtime=WorkspaceSubdocument(
                schema_id="runtime.v1",
                payload=runtime.to_dict(),
            ),
            dashboard=WorkspaceSubdocument(
                schema_id="dashboard.v1",
                payload={
                    "finding_count": len(findings),
                    "recommendation_count": len(recommendations),
                    "health": health.to_dict(),
                },
            ),
            ide=WorkspaceSubdocument(
                schema_id="ide.v1",
                payload={
                    "scan_id": scan.scan_id or "",
                    "citation_count": len(citations),
                    "has_review": review is not None,
                },
            ),
            fleet=WorkspaceSubdocument(
                schema_id="fleet.v1",
                payload=fleet.to_dict() if fleet else {},
            )
            if fleet
            else None,
            capabilities=WorkspaceSubdocument(
                schema_id="capabilities.v1",
                payload={"rule_pack_count": rule_pack_count},
            ),
        )

        if fleet is not None:
            fleet = type(fleet)(
                repository_count=fleet.repository_count,
                active_repositories=fleet.active_repositories,
                stale_repositories=fleet.stale_repositories,
                review_count=1 if review else 0,
                recommendation_count=fleet.recommendation_count,
                blocked_count=fleet.blocked_count,
                policy_evaluations=fleet.policy_evaluations,
                specialist_runs=fleet.specialist_runs,
                rule_pack_count=rule_pack_count,
            )

        return EngineeringWorkspace(
            workspace_id=workspace_id,
            repo_id=repo_id,
            scan_id=scan.scan_id or "",
            snapshot_id=snapshot_id,
            review=review,
            findings=findings,
            policy_results=policy_results,
            recommendations=recommendations,
            repository_summary=repo_summary,
            health=health,
            portfolio=portfolio,
            fleet=fleet,
            learning=learning,
            copilot_context=copilot,
            runtime_status=runtime,
            subdocuments=subdocuments,
            platform_version=PlatformVersion(
                platform_api_version=WORKSPACE_API_VERSION,
                engine_version=WORKSPACE_API_VERSION,
            ),
            provenance=PlatformProvenance(
                engine_name="engineering-workspace",
                engine_version=WORKSPACE_API_VERSION,
            ),
            confidence=PlatformConfidence(
                score=review.confidence.score if review else 0.7,
                source="workspace-builder",
            ),
            lifecycle=PlatformLifecycle(produced_at=datetime.now(UTC)),
            scope=PlatformScope.REPOSITORY,
            content_hash=content_hash,
        )
