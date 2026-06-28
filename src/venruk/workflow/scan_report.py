"""ScanReport-based workflow renderers — public contract for PR surfaces."""
from __future__ import annotations

import json
from typing import Any

from venruk.contracts.scan_report.v1 import ScanReport
from venruk.projections.personas import PersonaKind


def render_pr_comment(report: ScanReport, *, view: dict[str, Any] | None = None) -> str:
    """Markdown PR comment from ScanReport + optional PR View DTO."""
    s = report.summary
    lines = [
        "<!-- venruk-scan-report -->",
        f"## Venruk Review — {report.repo_id}",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Grade | **{s.get('grade', 'N/A')}** |",
        f"| Score | {s.get('overall_score', 0)} |",
        f"| Findings | {s.get('finding_count', 0)} |",
        f"| Critical | {s.get('critical_count', 0)} |",
        f"| High | {s.get('high_count', 0)} |",
        "",
    ]
    if view and view.get("widgets"):
        lines.append("### Decision queue")
        for w in view["widgets"]:
            if w.get("type") in ("decision_queue", "recommendation"):
                items = w.get("items") or w.get("data", {}).get("items", [])
                for item in items[:5]:
                    title = item.get("title", str(item)) if isinstance(item, dict) else str(item)
                    lines.append(f"- {title}")
        lines.append("")
    intel = report.intelligence.get("recommendations", {}).get("executive_summary", {})
    if intel.get("headline"):
        lines.append(f"_{intel['headline']}_")
    return "\n".join(lines)


def render_github_check(report: ScanReport, **kwargs: Any) -> dict[str, Any]:
    s = report.summary
    blocked = s.get("critical_count", 0) > 0
    conclusion = "failure" if blocked else "success"
    return {
        "name": kwargs.get("name", "Venruk"),
        "head_sha": kwargs.get("head_sha", ""),
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": f"Venruk ScanReport — grade {s.get('grade')}",
            "summary": f"Findings: {s.get('finding_count', 0)} | Score: {s.get('overall_score', 0)}",
            "text": render_pr_comment(report)[:65535],
        },
        "external_id": report.snapshot_id,
    }


def export_workflow_from_face(
    project_root: str | Any,
    *,
    persona: PersonaKind | str = PersonaKind.PR,
) -> tuple[ScanReport, dict[str, Any]]:
    from pathlib import Path

    from venruk.app.face_service import FaceService

    bundle = FaceService().build(Path(project_root), persist=False, persona=persona)
    view = FaceService().render_persona(bundle.workspace, persona, intelligence=bundle.intelligence)
    return bundle.report, view
