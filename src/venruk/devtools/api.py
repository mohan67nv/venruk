"""Developer tools API — explain, impact, reachability (Wave D)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.app.workspace_service import WorkspaceService
from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformScope,
    PlatformVersion,
)
from venruk.workspace.models import EngineeringWorkspace


def explain_finding(
    *,
    finding_id: str,
    workspace: EngineeringWorkspace | None = None,
    project_root: Path | str | None = None,
) -> dict[str, Any]:
    """Explain a finding from EngineeringWorkspace aggregates."""
    ws = _workspace(workspace, project_root)
    finding = _find_finding(ws, finding_id)
    if finding is None:
        return {"found": False, "finding_id": finding_id}
    fd = _as_dict(finding)
    review = ws.review
    return {
        "found": True,
        "finding_id": finding_id,
        "title": fd.get("title"),
        "severity": fd.get("severity"),
        "description": fd.get("description", ""),
        "location": fd.get("location") or {"file_path": fd.get("file_path")},
        "review_id": review.review_id if review else None,
        "review_status": review.status.value if review else None,
        "workspace_id": ws.workspace_id,
        "content_hash": ws.content_hash,
        **_trust_metadata("devtools-explain", confidence=0.95 if finding else 0.0),
    }


def analyze_impact(
    *,
    finding_id: str,
    workspace: EngineeringWorkspace | None = None,
    project_root: Path | str | None = None,
) -> dict[str, Any]:
    """Impact analysis derived from workspace findings and recommendations."""
    ws = _workspace(workspace, project_root)
    finding = _find_finding(ws, finding_id)
    if finding is None:
        return {"found": False, "finding_id": finding_id}
    fd = _as_dict(finding)
    severity = str(fd.get("severity", ""))
    related_recs = []
    for rec in ws.recommendations:
        rd = _as_dict(rec)
        if finding_id in str(rd.get("finding_ids", rd.get("related_findings", ""))):
            related_recs.append(rd.get("title") or rd.get("recommendation_id"))
    blast_radius = "high" if severity in ("CRITICAL", "HIGH") else "medium"
    if ws.health.blocked_recommendations:
        blast_radius = "high"
    return {
        "found": True,
        "finding_id": finding_id,
        "blast_radius": blast_radius,
        "severity": severity,
        "related_recommendations": related_recs[:5],
        "policy_results_count": len(ws.policy_results),
        "fleet_repositories": ws.fleet.repository_count if ws.fleet else 1,
        "workspace_id": ws.workspace_id,
        **_trust_metadata(
            "devtools-impact",
            confidence=0.85 if related_recs else 0.60,
        ),
    }


def reachability_summary(
    *,
    workspace: EngineeringWorkspace | None = None,
    project_root: Path | str | None = None,
) -> dict[str, Any]:
    """Reachability summary from latest scan metadata via workspace."""
    ws = _workspace(workspace, project_root)
    reachable = 0
    unreachable = 0
    unknown = 0
    for finding in ws.findings:
        fd = _as_dict(finding)
        meta = fd.get("metadata") or {}
        reach = meta.get("reachability") or {}
        status = str(reach.get("status", "unknown")).lower()
        if status == "reachable":
            reachable += 1
        elif status == "unreachable":
            unreachable += 1
        else:
            unknown += 1
    total = reachable + unreachable + unknown
    confidence = 0.90 if total > 0 and unknown == 0 else (0.60 if total > 0 and unknown < total else 0.35 if total > 0 else 0.50)
    return {
        "workspace_id": ws.workspace_id,
        "scan_id": ws.scan_id,
        "reachable": reachable,
        "unreachable": unreachable,
        "unknown": unknown,
        "total_findings": len(ws.findings),
        "risk_classification": ws.health.risk_classification,
        **_trust_metadata("devtools-reachability", confidence=confidence),
    }


def _workspace(
    workspace: EngineeringWorkspace | None,
    project_root: Path | str | None,
) -> EngineeringWorkspace:
    if workspace is not None:
        return workspace
    if project_root is None:
        raise ValueError("workspace or project_root required")
    return WorkspaceService().build(project_root, persist=False, notify_runtime=False)


def _find_finding(ws: EngineeringWorkspace, finding_id: str) -> Any | None:
    # Pass 1: exact ID match
    for finding in ws.findings:
        fd = _as_dict(finding)
        fid = str(fd.get("id") or fd.get("finding_id") or "")
        if fid == finding_id:
            return finding

    # Pass 2: title keyword match only when query is non-trivial
    query = finding_id.strip().lower()
    # Reject single-char, numeric-only, or known noise queries (< 3 non-digit chars)
    alpha = sum(1 for c in query if c.isalpha())
    if alpha < 3 or len(query) < 3:
        return None

    for finding in ws.findings:
        fd = _as_dict(finding)
        title = str(fd.get("title", "")).lower()
        # Word-boundary match: avoid substring false positives ("a" matching "attack", "001" matching "SAST-001-123")
        if f" {query} " in f" {title} " or title == query:
            return finding
    return None


def _as_dict(obj: Any) -> dict[str, Any]:
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    if isinstance(obj, dict):
        return obj
    return {"value": str(obj)}


def _trust_metadata(engine: str, *, confidence: float = 0.85) -> dict[str, Any]:
    pv = PlatformVersion(platform_api_version="devtools/1.0", engine_version="1.0.0")
    prov = PlatformProvenance(engine_name=engine, engine_version="1.0.0")
    conf = PlatformConfidence(score=confidence, source=engine)
    life = PlatformLifecycle()
    return {
        "platform_version": pv.to_dict(),
        "provenance": {"engine_name": prov.engine_name, "engine_version": prov.engine_version},
        "confidence": {"score": conf.score, "source": conf.source},
        "scope": PlatformScope.REPOSITORY.value,
        "lifecycle": life.produced_at.isoformat() if life.produced_at else None,
    }
