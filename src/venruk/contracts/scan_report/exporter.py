"""Export ScanReport v1 from canonical snapshot + intelligence services."""
from __future__ import annotations

import copy
import json
from typing import TYPE_CHECKING, Any

from venruk.contracts.scan_report.v1 import (
    DEVELOPER_ONLY_INTELLIGENCE_KEYS,
    EXECUTIVE_MAX_DECISIONS,
    SCAN_REPORT_SCHEMA_VERSION,
    ReportProfile,
    ScanReport,
)
from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.workspace.models import EngineeringWorkspace

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle


def apply_profile_redaction(intelligence: dict[str, Any], profile: ReportProfile) -> dict[str, Any]:
    """Profile-aware export filters — derived only, never mutates canonical intelligence."""
    if profile != ReportProfile.EXECUTIVE:
        return intelligence

    redacted = copy.deepcopy(intelligence)
    recommendations = redacted.get("recommendations")
    if not isinstance(recommendations, dict):
        return redacted

    for key in DEVELOPER_ONLY_INTELLIGENCE_KEYS:
        recommendations.pop(key, None)

    decision_queue = recommendations.get("decision_queue")
    if isinstance(decision_queue, dict):
        items = decision_queue.get("items", [])
        if isinstance(items, list):
            trimmed = items[:EXECUTIVE_MAX_DECISIONS]
            recommendations["decision_queue"] = {
                "items": trimmed,
                "count": len(trimmed),
            }

    return redacted


def export_scan_report(
    snapshot: IntelligenceSnapshot,
    workspace: EngineeringWorkspace,
    intelligence: IntelligenceBundle,
    *,
    profile: ReportProfile = ReportProfile.DEVELOPER,
) -> ScanReport:
    """Deterministic ScanReport export — no presentation objects."""
    ws = workspace
    repo = ws.repository_summary
    intelligence_payload = apply_profile_redaction(intelligence.to_dict(), profile)
    return ScanReport(
        schema_version=SCAN_REPORT_SCHEMA_VERSION,
        profile=profile,
        snapshot_id=snapshot.snapshot_id,
        scan_id=ws.scan_id,
        repo_id=ws.repo_id,
        tenant_id=snapshot.tenant_id,
        summary={
            "grade": repo.grade,
            "overall_score": repo.overall_score,
            "finding_count": repo.finding_count,
            "critical_count": repo.critical_count,
            "high_count": repo.high_count,
            "health_status": ws.health.status,
            "risk_classification": ws.health.risk_classification,
        },
        findings_summary={
            "total": len(ws.findings),
            "critical": ws.repository_summary.critical_count,
            "high": ws.repository_summary.high_count,
        },
        intelligence=intelligence_payload,
        provenance={
            "snapshot_id": snapshot.snapshot_id,
            "workspace_id": ws.workspace_id,
            "content_hash": ws.content_hash,
            "engine": ws.provenance.engine_name,
            "profile": profile.value,
        },
        content_hash=snapshot.content_hash,
        produced_at=ws.produced_at,
    )


def canonical_report_bytes(report: ScanReport) -> bytes:
    """Stable JSON bytes for determinism gates."""
    return json.dumps(report.to_dict(), sort_keys=True, separators=(",", ":")).encode("utf-8")


def redact_report(report: ScanReport, *, fields: frozenset[str] | None = None) -> dict[str, Any]:
    """Field-level redaction hook for enterprise roles (derived export)."""
    data = report.to_dict()
    if not fields:
        return data
    for key in fields:
        data.pop(key, None)
    return data
