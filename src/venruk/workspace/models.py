"""Engineering Workspace domain models — Phase 5 Wave B."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformScope,
    PlatformVersion,
    generate_id,
)
from venruk.workflow.models import Review

WORKSPACE_API_VERSION = "workspace/2.1"
SUBDOCUMENT_SCHEMA_VERSION = "1"


@dataclass(frozen=True)
class WorkspaceSubdocument:
    """Typed sub-payload within an EngineeringWorkspace aggregate."""

    schema_id: str
    payload: dict[str, Any]
    version: str = SUBDOCUMENT_SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_id": self.schema_id,
            "version": self.version,
            "payload": self.payload,
        }


@dataclass(frozen=True)
class WorkspaceSubdocuments:
    """Versioned subdocuments — downstream consumers use Gen1 APIs, not raw scan fields."""

    review: WorkspaceSubdocument | None = None
    runtime: WorkspaceSubdocument | None = None
    dashboard: WorkspaceSubdocument | None = None
    ide: WorkspaceSubdocument | None = None
    fleet: WorkspaceSubdocument | None = None
    capabilities: WorkspaceSubdocument | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for name in ("review", "runtime", "dashboard", "ide", "fleet", "capabilities"):
            doc = getattr(self, name)
            if doc is not None:
                out[name] = doc.to_dict()
        return out


@dataclass(frozen=True)
class RepositorySummary:
    repo_id: str
    scan_id: str
    finding_count: int
    critical_count: int
    high_count: int
    grade: str
    overall_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_id": self.repo_id,
            "scan_id": self.scan_id,
            "finding_count": self.finding_count,
            "critical_count": self.critical_count,
            "high_count": self.high_count,
            "grade": self.grade,
            "overall_score": self.overall_score,
        }


@dataclass(frozen=True)
class FleetStatistics:
    repository_count: int
    active_repositories: int
    stale_repositories: int
    review_count: int
    recommendation_count: int
    blocked_count: int
    policy_evaluations: int
    specialist_runs: int
    rule_pack_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "repository_count": self.repository_count,
            "active_repositories": self.active_repositories,
            "stale_repositories": self.stale_repositories,
            "review_count": self.review_count,
            "recommendation_count": self.recommendation_count,
            "blocked_count": self.blocked_count,
            "policy_evaluations": self.policy_evaluations,
            "specialist_runs": self.specialist_runs,
            "rule_pack_count": self.rule_pack_count,
        }


@dataclass(frozen=True)
class HealthSnapshot:
    status: str
    risk_classification: str
    blocked_recommendations: int
    approval_required: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "risk_classification": self.risk_classification,
            "blocked_recommendations": self.blocked_recommendations,
            "approval_required": self.approval_required,
        }


@dataclass(frozen=True)
class PortfolioSnapshot:
    organization_id: str
    total_repositories: int
    active_repositories: int
    stale_repositories: int
    average_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "organization_id": self.organization_id,
            "total_repositories": self.total_repositories,
            "active_repositories": self.active_repositories,
            "stale_repositories": self.stale_repositories,
            "average_score": self.average_score,
        }


@dataclass(frozen=True)
class LearningSnapshot:
    outcome_count: int
    governed_outcomes: int
    organization_id: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "outcome_count": self.outcome_count,
            "governed_outcomes": self.governed_outcomes,
            "organization_id": self.organization_id,
        }


@dataclass(frozen=True)
class CopilotContextSnapshot:
    scan_id: str
    citation_count: int
    has_review: bool
    review_id: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "scan_id": self.scan_id,
            "citation_count": self.citation_count,
            "has_review": self.has_review,
            "review_id": self.review_id,
        }


@dataclass(frozen=True)
class RuntimeStatus:
    last_sync_at: datetime
    cache_valid: bool
    pending_refresh: bool
    event_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "last_sync_at": self.last_sync_at.isoformat(),
            "cache_valid": self.cache_valid,
            "pending_refresh": self.pending_refresh,
            "event_count": self.event_count,
        }


@dataclass(frozen=True)
class EngineeringWorkspace:
    """
    Pure intelligence read model — no presentation (widgets, cards, HTML).

    Never performs scanning, reasoning, governance, learning, or AI.
    Projections and ScanReport are derived separately.
    """

    workspace_id: str
    repo_id: str
    scan_id: str
    snapshot_id: str
    review: Review | None
    findings: tuple[Any, ...]
    policy_results: tuple[Any, ...]
    recommendations: tuple[Any, ...]
    repository_summary: RepositorySummary
    health: HealthSnapshot
    portfolio: PortfolioSnapshot | None
    fleet: FleetStatistics | None
    learning: LearningSnapshot | None
    copilot_context: CopilotContextSnapshot
    runtime_status: RuntimeStatus
    platform_version: PlatformVersion
    provenance: PlatformProvenance
    confidence: PlatformConfidence
    lifecycle: PlatformLifecycle
    scope: PlatformScope
    content_hash: str
    subdocuments: WorkspaceSubdocuments | None = None
    produced_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, Any]:
        return {
            "workspace_id": self.workspace_id,
            "repo_id": self.repo_id,
            "scan_id": self.scan_id,
            "snapshot_id": self.snapshot_id,
            "review": self.review.to_dict() if self.review else None,
            "finding_count": len(self.findings),
            "recommendation_count": len(self.recommendations),
            "policy_result_count": len(self.policy_results),
            "repository_summary": self.repository_summary.to_dict(),
            "health": self.health.to_dict(),
            "portfolio": self.portfolio.to_dict() if self.portfolio else None,
            "fleet": self.fleet.to_dict() if self.fleet else None,
            "learning": self.learning.to_dict() if self.learning else None,
            "copilot_context": self.copilot_context.to_dict(),
            "runtime_status": self.runtime_status.to_dict(),
            "subdocuments": self.subdocuments.to_dict() if self.subdocuments else {},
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


def build_workspace_id(scan_id: str, repo_id: str) -> str:
    return generate_id("workspace", scan_id, repo_id)
