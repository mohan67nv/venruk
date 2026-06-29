"""
Report generator — unified facade.

Primary path: ScanReport v1 via Face pipeline (Architecture Freeze v3).
Legacy path: ScanResult direct renderers (deprecated, compatibility only).
"""
from __future__ import annotations

import warnings
from pathlib import Path
from typing import Literal

from venruk.core.models import ScanResult

ReportFormat = Literal["json", "sarif", "markdown", "md", "html", "terminal", "pdf"]


def generate_face_report(
    project_root: Path | str,
    format: ReportFormat = "json",
    output_path: Path | None = None,
    *,
    profile: str = "developer",
    persona: str | None = None,
    persist: bool = False,
) -> str:
    """Generate export from ScanReport v1 — preferred public contract."""
    from venruk.app.face_service import FaceService
    from venruk.contracts.scan_report.v1 import ReportProfile
    from venruk.reports.scan_report_renderer import generate_from_scan_report

    try:
        prof = ReportProfile(profile)
    except ValueError as exc:
        raise ValueError(f"Unknown report profile: {profile}") from exc

    root = Path(project_root).resolve()
    bundle = FaceService().build(
        root,
        persist=persist,
        report_profile=prof,
        persona=persona,
    )
    export_fmt: ReportFormat = "markdown" if format == "md" else format
    result = generate_from_scan_report(
        bundle.report,
        format=export_fmt,
        output_path=output_path,
        project_root=root,
    )
    return result


def generate_report(
    result: ScanResult,
    format: ReportFormat = "json",
    output_path: Path | None = None,
    *,
    project_root: Path | str | None = None,
) -> str:
    """
    Generate a report in the requested format.

    When ``project_root`` is provided and format is a ScanReport export format,
    delegates to ``generate_face_report()`` (preferred).
    """
    fmt = format.lower().strip()
    if project_root is not None and fmt in ("json", "sarif", "markdown", "md", "html", "terminal", "pdf"):
        return generate_face_report(project_root, format=fmt, output_path=output_path, persist=False)

    warnings.warn(
        "generate_report(ScanResult) is deprecated; use generate_face_report() for ScanReport v1.",
        DeprecationWarning,
        stacklevel=2,
    )

    if fmt == "json":
        from venruk.reports.json_report import generate_json_report
        return generate_json_report(result, output_path)

    elif fmt == "sarif":
        from venruk.reports.sarif import generate_sarif_report
        return generate_sarif_report(result, output_path)

    elif fmt in ("markdown", "md"):
        from venruk.reports.markdown import generate_markdown_report
        return generate_markdown_report(result, output_path)

    elif fmt == "html":
        from venruk.reports.html import generate_html_report
        return generate_html_report(result, output_path)

    elif fmt == "terminal":
        from venruk.contracts.scan_report.v1 import SCAN_REPORT_SCHEMA_VERSION, ReportProfile, ScanReport
        from venruk.reports.scan_report_renderer import _terminal

        stub = ScanReport(
            schema_version=SCAN_REPORT_SCHEMA_VERSION,
            profile=ReportProfile.DEVELOPER,
            snapshot_id="legacy",
            scan_id=result.scan_id or "",
            repo_id=result.project_name or "unknown",
            tenant_id="default",
            summary={
                "grade": result.scores.grade.value if result.scores else "N/A",
                "overall_score": result.scores.overall_score if result.scores else 0,
                "finding_count": len(result.findings),
            },
            findings_summary={"total": len(result.findings)},
            intelligence={},
            provenance={"legacy_scan_result": True},
            content_hash=result.scan_id or "legacy",
        )
        content = _terminal(stub)
        if output_path is not None:
            output_path.write_text(content, encoding="utf-8")
        return content

    else:
        raise ValueError(
            f"Unsupported report format: '{format}'. "
            "Choose from: json, sarif, markdown, html, terminal, pdf"
        )


def infer_format_from_path(path: Path) -> ReportFormat:
    """Infer report format from file extension."""
    ext = path.suffix.lower()
    mapping: dict[str, ReportFormat] = {
        ".json": "json",
        ".sarif": "sarif",
        ".md": "markdown",
        ".markdown": "markdown",
        ".html": "html",
        ".htm": "html",
        ".pdf": "pdf",
    }
    return mapping.get(ext, "json")
