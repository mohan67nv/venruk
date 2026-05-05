"""Developer workflow domain models — Phase 5 P5-5."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from venruk.core.models import Finding
from venruk.governance.models import GovernedRecommendation, PolicyEvaluationResult
from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformScope,
    PlatformVersion,
    generate_id,
)
from venruk.specialists.models import EvidenceItem

WORKFLOW_API_VERSION = "workflow/1.0"


class ReviewStatus(str, Enum):
    PASS = "pass"
    WARN = "warn"
    BLOCK = "block"
    APPROVAL_REQUIRED = "approval_required"


class RenderTarget(str, Enum):
    GITHUB_PR = "github_pr"
    GITHUB_CHECK = "github_check"
    GITLAB_MR = "gitlab_mr"
    AZURE_DEVOPS = "azure_devops"
    BITBUCKET = "bitbucket"
    CLI = "cli"
    MARKDOWN = "markdown"
    DASHBOARD = "dashboard"
    REST = "rest"
    IDE = "ide"
    SARIF = "sarif"
    JSON = "json"


@dataclass(frozen=True)
class SuggestedFix:
    """Deterministic fix suggestion — infrastructure only, no auto-apply."""

    fix_id: str
    title: str
    description: str
    affected_files: tuple[str, ...]
    patch_hint: str
    confidence: float
    recommendation_id: str
    finding_id: str
    deterministic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "fix_id": self.fix_id,
            "title": self.title,
            "description": self.description,
            "affected_files": list(self.affected_files),
            "patch_hint": self.patch_hint,
            "confidence": self.confidence,
            "recommendation_id": self.recommendation_id,
            "finding_id": self.finding_id,
            "deterministic": self.deterministic,
        }


@dataclass(frozen=True)
class ReviewRiskSummary:
    critical_count: int
    high_count: int
    blocked_count: int
    approval_required_count: int
    overall_status: ReviewStatus
    risk_classification: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "critical_count": self.critical_count,
            "high_count": self.high_count,
            "blocked_count": self.blocked_count,
            "approval_required_count": self.approval_required_count,
            "overall_status": self.overall_status.value,
            "risk_classification": self.risk_classification,
        }


@dataclass(frozen=True)
class Review:
    """
    Canonical review object — single source for every developer workflow.

    Consumes governed recommendations; never performs scanning or analysis.
    """

    review_id: str
    scan_id: str
    repo_id: str
    findings: tuple[Finding, ...]
    recommendations: tuple[GovernedRecommendation, ...]
    policy_results: tuple[PolicyEvaluationResult, ...]
    evidence: tuple[EvidenceItem, ...]
    suggested_fixes: tuple[SuggestedFix, ...]
    risk_summary: ReviewRiskSummary
    related_files: tuple[str, ...]
    platform_version: PlatformVersion
    provenance: PlatformProvenance
    confidence: PlatformConfidence
    lifecycle: PlatformLifecycle
    scope: PlatformScope
    content_hash: str
    produced_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def status(self) -> ReviewStatus:
        return self.risk_summary.overall_status

    def to_dict(self) -> dict[str, Any]:
        return {
            "review_id": self.review_id,
            "scan_id": self.scan_id,
            "repo_id": self.repo_id,
            "status": self.status.value,
            "finding_count": len(self.findings),
            "recommendation_count": len(self.recommendations),
            "policy_result_count": len(self.policy_results),
            "suggested_fix_count": len(self.suggested_fixes),
            "related_files": list(self.related_files),
            "risk_summary": self.risk_summary.to_dict(),
            "platform_version": self.platform_version.to_dict(),
            "provenance": {
                "engine_name": self.provenance.engine_name,
                "engine_version": self.provenance.engine_version,
            },
            "confidence": {
                "score": self.confidence.score,
                "source": self.confidence.source,
            },
            "scope": self.scope.value,
            "content_hash": self.content_hash,
            "produced_at": self.produced_at.isoformat(),
        }


def build_review_id(scan_id: str, repo_id: str) -> str:
    return generate_id("review", scan_id, repo_id)
