"""EngineeringProjection — immutable SSOT handoff (Face S3)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.intelligence.services.serialization import recommendation_action_item


@dataclass(frozen=True)
class PlatformIntelligenceDomains:
    """Grouped Platform Intelligence — mirrors IntelligenceBundle domains."""

    repository: dict[str, Any]
    engineering: dict[str, Any]
    delivery: dict[str, Any]
    risk: dict[str, Any]
    recommendations: dict[str, Any]

    @classmethod
    def from_bundle(cls, bundle: Any) -> PlatformIntelligenceDomains:
        return cls(
            repository=bundle.repository.to_dict(),
            engineering=bundle.engineering.to_dict(),
            delivery=bundle.delivery.to_dict(),
            risk=bundle.risk.to_dict(),
            recommendations=bundle.recommendations.to_dict(),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "repository": self.repository,
            "engineering": self.engineering,
            "delivery": self.delivery,
            "risk": self.risk,
            "recommendations": self.recommendations,
        }


@dataclass(frozen=True)
class WorkspaceProjectionContext:
    """Workspace fields required for widget derivation — no UI, no widgets."""

    health_status: str
    risk_classification: str
    blocked_recommendations: int
    approval_required: int
    finding_count: int
    critical_count: int
    high_count: int
    grade: str
    overall_score: float
    decision_items: tuple[dict[str, Any], ...]
    hotspot_files: tuple[dict[str, Any], ...]
    policy_results_count: int
    blocked_policies: int
    security_finding_count: int
    dependency_finding_count: int
    secret_finding_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "health_status": self.health_status,
            "risk_classification": self.risk_classification,
            "blocked_recommendations": self.blocked_recommendations,
            "approval_required": self.approval_required,
            "finding_count": self.finding_count,
            "critical_count": self.critical_count,
            "high_count": self.high_count,
            "grade": self.grade,
            "overall_score": self.overall_score,
            "decision_items": list(self.decision_items),
            "hotspot_files": list(self.hotspot_files),
            "policy_results_count": self.policy_results_count,
            "blocked_policies": self.blocked_policies,
            "security_finding_count": self.security_finding_count,
            "dependency_finding_count": self.dependency_finding_count,
            "secret_finding_count": self.secret_finding_count,
        }


@dataclass(frozen=True)
class EngineeringProjection:
    """
    Immutable read model produced by ProjectionBuilder.

    Nothing below this layer reads scanner outputs or raw workspace widgets.
    ViewDTO / ScanReport widgets derive from this structure at read time.
    """

    snapshot_id: str
    repo_id: str
    scan_id: str
    produced_at: str | None
    summary: dict[str, Any]
    intelligence: PlatformIntelligenceDomains
    workspace: WorkspaceProjectionContext
    decisions: tuple[dict[str, Any], ...] = ()
    source_workspace: Any | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "repo_id": self.repo_id,
            "scan_id": self.scan_id,
            "produced_at": self.produced_at,
            "summary": self.summary,
            "intelligence": self.intelligence.to_dict(),
            "workspace": self.workspace.to_dict(),
            "decisions": list(self.decisions),
        }


def _finding_category(finding: Any) -> str:
    category = getattr(finding, "category", None)
    if category is None:
        return ""
    return str(getattr(category, "value", category)).lower()


def _hotspot_files(findings: tuple[Any, ...], *, limit: int = 5) -> tuple[dict[str, Any], ...]:
    counts: dict[str, int] = {}
    for finding in findings:
        location = getattr(finding, "location", None)
        path = getattr(location, "file_path", None) if location else None
        if not path:
            continue
        counts[str(path)] = counts.get(str(path), 0) + 1
    ranked = sorted(counts.items(), key=lambda item: item[1], reverse=True)
    return tuple({"path": path, "finding_count": count} for path, count in ranked[:limit])


def _blocked_policy_count(policy_results: tuple[Any, ...]) -> int:
    blocked = 0
    for result in policy_results:
        verdict = getattr(getattr(result, "verdict", None), "value", getattr(result, "verdict", ""))
        if str(verdict).lower() in {"block", "require_approval"}:
            blocked += 1
    return blocked


def build_engineering_projection(workspace: Any, intelligence: Any) -> EngineeringProjection:
    """Merge workspace + intelligence into immutable EngineeringProjection."""
    repo = workspace.repository_summary
    health = workspace.health
    findings = workspace.findings
    produced_at = workspace.produced_at.isoformat() if workspace.produced_at else None

    finding_by_id = {getattr(f, "id", ""): f for f in findings if getattr(f, "id", "")}
    decision_items_list: list[dict[str, Any]] = []
    for rec in workspace.recommendations[:12]:
        item = recommendation_action_item(rec, scan_id=repo.scan_id)
        fid = str(item.get("finding_id") or "")
        if fid and fid in finding_by_id:
            finding = finding_by_id[fid]
            item["file_path"] = finding.location.file_path
            item["line_number"] = finding.location.start_line
            item["rule_id"] = finding.rule_id
        decision_items_list.append(item)
    decision_items = tuple(decision_items_list)
    # Lazy import breaks the projections ↔ reasoning coordinator import cycle.
    from venruk.reasoning.coordinator import get_reasoning_coordinator

    comparative_decisions = tuple(
        d.to_dict()
        for d in get_reasoning_coordinator()
        .reason(workspace, intelligence, strategy="comparative")
        .comparative_decisions
    )
    dependency_count = sum(
        1 for f in findings if _finding_category(f) in {"dependency", "supply_chain"}
    )
    secret_count = sum(1 for f in findings if _finding_category(f) == "secret")
    security_count = sum(1 for f in findings if _finding_category(f) == "security")

    return EngineeringProjection(
        snapshot_id=workspace.snapshot_id or workspace.workspace_id,
        repo_id=repo.repo_id,
        scan_id=repo.scan_id,
        produced_at=produced_at,
        summary={
            "finding_count": repo.finding_count,
            "critical_count": repo.critical_count,
            "high_count": repo.high_count,
            "grade": repo.grade,
            "overall_score": repo.overall_score,
            "health_status": health.status,
            "risk_classification": health.risk_classification,
        },
        intelligence=PlatformIntelligenceDomains.from_bundle(intelligence),
        workspace=WorkspaceProjectionContext(
            health_status=health.status,
            risk_classification=health.risk_classification,
            blocked_recommendations=health.blocked_recommendations,
            approval_required=health.approval_required,
            finding_count=repo.finding_count,
            critical_count=repo.critical_count,
            high_count=repo.high_count,
            grade=repo.grade,
            overall_score=repo.overall_score,
            decision_items=decision_items,
            hotspot_files=_hotspot_files(findings),
            policy_results_count=len(workspace.policy_results),
            blocked_policies=_blocked_policy_count(workspace.policy_results),
            security_finding_count=security_count,
            dependency_finding_count=dependency_count,
            secret_finding_count=secret_count,
        ),
        decisions=comparative_decisions,
        source_workspace=workspace,
    )
