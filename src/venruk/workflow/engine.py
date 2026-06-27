"""Review Engine — aggregates governed intelligence into canonical Review objects."""
from __future__ import annotations

from datetime import UTC, datetime

from venruk.core.models import Finding, ScanResult, Severity
from venruk.governance.models import GovernanceAnalysisPayload
from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformResult,
    PlatformScope,
    PlatformVersion,
    generate_id,
)
from venruk.specialists.models import EvidenceItem
from venruk.utils.logger import get_logger
from venruk.workflow.fixes import build_suggested_fixes
from venruk.workflow.models import (
    WORKFLOW_API_VERSION,
    Review,
    ReviewRiskSummary,
    ReviewStatus,
    build_review_id,
)

logger = get_logger(__name__)


class ReviewEngine:
    """
    Consumes governed recommendations and scan findings.

    Does NOT perform scanning, specialist analysis, governance, learning, or Copilot.
    """

    def create_review(
        self,
        scan_result: ScanResult,
        governance_result: PlatformResult,
        *,
        repo_id: str | None = None,
    ) -> Review:
        payload = governance_result.payload
        if not isinstance(payload, GovernanceAnalysisPayload):
            recommendations = ()
            blocked = 0
            approval = 0
        else:
            recommendations = payload.recommendations
            blocked = payload.blocked_count
            approval = payload.approval_required_count

        findings = tuple(scan_result.findings or [])
        policy_results = tuple(
            pr for gov in recommendations for pr in gov.policy_results
        )
        evidence: list[EvidenceItem] = []
        related_files: set[str] = set()
        for gov in recommendations:
            for item in gov.recommendation.evidence.items:
                evidence.append(item)
            related_files.update(gov.recommendation.evidence.files)
            related_files.update(gov.recommendation.affected_components)

        for f in findings:
            if f.location and f.location.file_path:
                related_files.add(f.location.file_path)

        suggested_fixes = build_suggested_fixes(recommendations)
        risk = self._build_risk_summary(findings, recommendations, blocked, approval)
        repo = repo_id or scan_result.project_name or governance_result.repo_id
        scan_id = scan_result.scan_id or governance_result.scan_id
        review_id = build_review_id(scan_id, repo)

        content_parts = [review_id, scan_id, repo, str(len(findings)), str(len(recommendations))]
        content_hash = generate_id("review-content", *content_parts)

        review = Review(
            review_id=review_id,
            scan_id=scan_id,
            repo_id=repo,
            findings=findings,
            recommendations=recommendations,
            policy_results=policy_results,
            evidence=tuple(evidence),
            suggested_fixes=suggested_fixes,
            risk_summary=risk,
            related_files=tuple(sorted(related_files)),
            platform_version=PlatformVersion(
                platform_api_version=WORKFLOW_API_VERSION,
                engine_version=WORKFLOW_API_VERSION,
            ),
            provenance=PlatformProvenance(
                engine_name="workflow-review",
                engine_version=WORKFLOW_API_VERSION,
            ),
            confidence=PlatformConfidence(
                score=self._aggregate_confidence(recommendations),
                source="review-engine",
                explanation="Aggregated from governed recommendations",
            ),
            lifecycle=PlatformLifecycle(produced_at=datetime.now(UTC)),
            scope=PlatformScope.REPOSITORY,
            content_hash=content_hash,
        )
        logger.info(
            "review_created",
            review_id=review_id,
            findings=len(findings),
            recommendations=len(recommendations),
            status=risk.overall_status.value,
        )
        return review

    def _build_risk_summary(
        self,
        findings: tuple[Finding, ...],
        recommendations: tuple,
        blocked: int,
        approval: int,
    ) -> ReviewRiskSummary:
        critical = sum(1 for f in findings if f.severity == Severity.CRITICAL)
        high = sum(1 for f in findings if f.severity == Severity.HIGH)
        if blocked > 0:
            status = ReviewStatus.BLOCK
            risk_class = "critical"
        elif approval > 0:
            status = ReviewStatus.APPROVAL_REQUIRED
            risk_class = "high"
        elif critical > 0 or high > 0:
            status = ReviewStatus.WARN
            risk_class = "medium" if critical == 0 else "high"
        else:
            status = ReviewStatus.PASS
            risk_class = "acceptable"

        if recommendations:
            top = max(
                recommendations,
                key=lambda g: {"critical": 4, "high": 3, "medium": 2, "low": 1, "acceptable": 0}.get(
                    g.governance.risk_classification.value, 0
                ),
            )
            risk_class = top.governance.risk_classification.value

        return ReviewRiskSummary(
            critical_count=critical,
            high_count=high,
            blocked_count=blocked,
            approval_required_count=approval,
            overall_status=status,
            risk_classification=risk_class,
        )

    def _aggregate_confidence(self, recommendations: tuple) -> float:
        if not recommendations:
            return 0.7
        scores = [g.recommendation.confidence for g in recommendations]
        return round(sum(scores) / len(scores), 3)
