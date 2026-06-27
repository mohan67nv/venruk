"""Workspace analytics widgets — debt trends, hotspots, compliance (Wave D)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.compliance.reporter import ComplianceReporter
from venruk.store import StoreFactory
from venruk.workspace.models import DashboardKind, DashboardModel, EngineeringWorkspace


def build_extended_dashboards(
    *,
    repo_summary: Any,
    findings: tuple[Any, ...],
    policy_results: tuple[Any, ...],
    health: Any,
    scan_id: str,
    project_root: Path | None,
) -> tuple[DashboardModel, ...]:
    """Additional dashboard views for Wave D."""
    trend_points = _scan_trend_points(project_root)
    hotspot_points = _hotspot_points_from_findings(findings)
    trends = DashboardModel(
        kind=DashboardKind.TRENDS,
        title="Trends Dashboard",
        widgets=(
            {"type": "debt_trend", "title": "Technical Debt Trend", "points": trend_points},
            {"type": "hotspot_evolution", "title": "Hotspot Evolution", "points": hotspot_points},
            {"type": "score", "score": repo_summary.overall_score},
        ),
    )
    package = ComplianceReporter().generate(list(findings), scan_id=scan_id)
    compliance = DashboardModel(
        kind=DashboardKind.COMPLIANCE,
        title="Compliance Dashboard",
        widgets=(
            {
                "type": "compliance_summary",
                "frameworks": list(package.frameworks),
                "controls_triggered": package.scan_summary.get("controls_triggered", 0),
            },
            {"type": "finding_count", "count": len(findings)},
        ),
    )
    policy = DashboardModel(
        kind=DashboardKind.POLICY,
        title="Policy Dashboard",
        widgets=(
            {
                "type": "policy_results",
                "count": len(policy_results),
                "items": [_policy_dict(p) for p in policy_results[:20]],
            },
            {
                "type": "governance_health",
                "blocked": health.blocked_recommendations,
                "approval_required": health.approval_required,
            },
        ),
    )
    return (trends, compliance, policy)


def build_trends_dashboard(
    workspace: EngineeringWorkspace,
    project_root: Path | None,
) -> DashboardModel:
    return build_extended_dashboards(
        repo_summary=workspace.repository_summary,
        findings=workspace.findings,
        policy_results=workspace.policy_results,
        health=workspace.health,
        scan_id=workspace.scan_id,
        project_root=project_root,
    )[0]


def _scan_trend_points(project_root: Path | None) -> list[dict[str, Any]]:
    if project_root is None:
        return []
    try:
        store = StoreFactory.resolve(project_root)
        scans = store.list_scans()[:10]
        points = []
        for manifest in reversed(scans):
            try:
                scan = store.load_scan(manifest.scan_id)
                score = scan.scores.overall_score if scan.scores else 0.0
                points.append(
                    {
                        "scan_id": manifest.scan_id,
                        "score": score,
                        "findings": len(scan.findings),
                        "at": str(manifest.created_at),
                    }
                )
            except Exception:
                continue
        return points
    except Exception:
        return []


def _hotspot_points_from_findings(findings: tuple[Any, ...]) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for finding in findings:
        fd = finding.to_dict() if hasattr(finding, "to_dict") else {}
        path = fd.get("file_path") or (fd.get("location") or {}).get("file_path", "unknown")
        counts[str(path)] = counts.get(str(path), 0) + 1
    ranked = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:10]
    return [{"file_path": path, "finding_count": count} for path, count in ranked]


def _policy_dict(pol: Any) -> dict[str, Any]:
    if hasattr(pol, "to_dict"):
        return pol.to_dict()
    if isinstance(pol, dict):
        return pol
    return {"value": str(pol)}
