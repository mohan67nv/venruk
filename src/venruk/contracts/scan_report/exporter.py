"""Export ScanReport v1 from canonical snapshot + intelligence services."""
from __future__ import annotations

from typing import Any

from venruk.contracts.scan_report.v1 import SCAN_REPORT_SCHEMA_VERSION, ReportProfile, ScanReport
from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.intelligence.services.bundle import IntelligenceBundle
from venruk.workspace.models import EngineeringWorkspace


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
        intelligence=intelligence.to_dict(),
        provenance={
            "snapshot_id": snapshot.snapshot_id,
            "workspace_id": ws.workspace_id,
            "content_hash": ws.content_hash,
            "engine": ws.provenance.engine_name,
            "profile": profile.value,
        },
        content_hash=snapshot.content_hash,
    )


def redact_report(report: ScanReport, *, fields: frozenset[str] | None = None) -> dict[str, Any]:
    """Field-level redaction hook for enterprise roles (derived export)."""
    data = report.to_dict()
    if not fields:
        return data
    for key in fields:
        data.pop(key, None)
    return data
