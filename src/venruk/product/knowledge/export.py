"""Export Pipeline (K5) — ENG-0406 binding for EKPP artifacts.

All markdown/html/pdf/json exports flow through ``reports.scan_report_renderer``
(Export Engine). No bespoke exporters (program §10).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from venruk.contracts.scan_report.v1 import SCAN_REPORT_SCHEMA_VERSION, ReportProfile, ScanReport
from venruk.product.knowledge.models import content_hash

ExportFormat = Literal["markdown", "md", "html", "json", "pdf"]
ENG0406_MODULE = "venruk.reports.scan_report_renderer"


def artifact_to_scan_report(
    *,
    artifact_kind: str,
    artifact_id: str,
    payload: dict[str, Any],
    repo_id: str,
    snapshot_id: str,
    scan_id: str = "",
) -> ScanReport:
    """Wrap an EKPP artifact as ScanReport v1 for ENG-0406 export."""
    summary = _summary_from_payload(artifact_kind, payload)
    chash = str(payload.get("content_hash") or content_hash(payload))
    profile = ReportProfile.EXECUTIVE if artifact_kind == "report" else ReportProfile.DEVELOPER
    return ScanReport(
        schema_version=SCAN_REPORT_SCHEMA_VERSION,
        profile=profile,
        snapshot_id=snapshot_id,
        scan_id=scan_id or snapshot_id,
        repo_id=repo_id,
        tenant_id="default",
        summary=summary,
        findings_summary={"artifact_kind": artifact_kind},
        intelligence={"ekpp_artifact": payload},
        provenance={
            "ekpp": True,
            "artifact_kind": artifact_kind,
            "artifact_id": artifact_id,
            "export_engine": "ENG-0406",
        },
        content_hash=chash,
    )


def _summary_from_payload(artifact_kind: str, payload: dict[str, Any]) -> dict[str, Any]:
    if artifact_kind == "blueprint":
        return {
            "title": payload.get("title", ""),
            "kind": payload.get("kind", ""),
            "section_count": len(payload.get("sections", [])),
            "grade": "n/a",
            "overall_score": 0,
            "finding_count": 0,
        }
    if artifact_kind == "report":
        metrics = payload.get("metrics", {})
        return {
            "title": f"{payload.get('kind', 'report')} report",
            "grade": metrics.get("grade", "n/a"),
            "overall_score": metrics.get("health_score", 0),
            "finding_count": metrics.get("finding_count", 0),
        }
    if artifact_kind == "passport":
        health = payload.get("health", {})
        identity = payload.get("identity", {})
        return {
            "title": "Engineering Passport",
            "grade": health.get("grade", identity.get("grade", "n/a")),
            "overall_score": health.get("score", identity.get("health_score", 0)),
            "finding_count": 0,
        }
    return {"title": artifact_kind, "grade": "n/a", "overall_score": 0, "finding_count": 0}


class ExportPipeline:
    """Thin binding to ENG-0406 ``generate_from_scan_report``."""

    ENG_ID = "ENG-0406"

    def export(
        self,
        report: ScanReport,
        fmt: ExportFormat,
        *,
        output_path: Path | None = None,
        project_root: Path | str | None = None,
    ) -> str:
        from venruk.reports.scan_report_renderer import generate_from_scan_report

        export_fmt: ExportFormat = "markdown" if fmt == "md" else fmt
        return generate_from_scan_report(
            report,
            format=export_fmt,
            output_path=output_path,
            project_root=project_root,
        )

    def artifact_view(self, artifact_kind: str, payload: dict[str, Any]) -> dict[str, Any]:
        """View DTO for ENG-0415/0416 collaboration renderers."""
        widgets: list[dict[str, Any]] = []
        if artifact_kind == "report":
            metrics = payload.get("metrics", {})
            widgets = [
                {"widget_type": "kpi", "title": "Grade", "value": metrics.get("grade", "n/a")},
                {
                    "widget_type": "kpi",
                    "title": "Health",
                    "value": metrics.get("health_score", 0),
                },
            ]
        elif artifact_kind == "blueprint":
            widgets = [
                {
                    "widget_type": "summary",
                    "title": payload.get("title", "Blueprint"),
                    "value": len(payload.get("sections", [])),
                }
            ]
        elif artifact_kind == "passport":
            health = payload.get("health", {})
            widgets = [
                {"widget_type": "kpi", "title": "Grade", "value": health.get("grade", "n/a")},
                {"widget_type": "kpi", "title": "Score", "value": health.get("score", 0)},
            ]
        return {
            "kind": artifact_kind,
            "title": payload.get("title", artifact_kind),
            "widgets": widgets,
        }
