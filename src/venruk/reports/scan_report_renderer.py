"""Render ScanReport v1 to export surfaces — no analysis."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from venruk.contracts.scan_report.v1 import ScanReport

ExportFormat = Literal["json", "markdown", "md", "html", "terminal", "sarif", "pdf"]


def generate_from_scan_report(
    report: ScanReport,
    format: ExportFormat = "json",
    output_path: Path | None = None,
    *,
    project_root: Path | str | None = None,
) -> str:
    fmt = format.lower().strip()
    if fmt == "json":
        content = json.dumps(report.to_dict(), indent=2)
    elif fmt in ("markdown", "md"):
        content = _markdown(report)
    elif fmt == "html":
        content = _html(report)
    elif fmt == "terminal":
        content = _terminal(report)
    elif fmt == "sarif":
        from venruk.platform.observability import sarif_export_latency, slo_timer

        with slo_timer("sarif_export", sarif_export_latency):
            content = _sarif(report, project_root=project_root)
    elif fmt == "pdf":
        content = _pdf(report)
    else:
        raise ValueError(f"Unsupported format: {format}")

    if output_path is not None:
        if fmt == "pdf":
            output_path.write_bytes(content if isinstance(content, bytes) else content.encode("latin-1"))
        else:
            output_path.write_text(content if isinstance(content, str) else content.decode("utf-8"), encoding="utf-8")
    return content if isinstance(content, str) else content.decode("latin-1")


def _markdown(report: ScanReport) -> str:
    s = report.summary
    lines = [
        f"# Venruk ScanReport — {report.repo_id}",
        "",
        f"- Profile: `{report.profile.value}`",
        f"- Grade: **{s.get('grade', 'N/A')}**",
        f"- Score: {s.get('overall_score', 0)}",
        f"- Findings: {s.get('finding_count', 0)}",
        "",
        "## Intelligence",
        "",
        f"```json\n{json.dumps(report.intelligence, indent=2)}\n```",
    ]
    return "\n".join(lines)


def _html(report: ScanReport) -> str:
    s = report.summary
    return f"""<!DOCTYPE html>
<html><head><title>Venruk ScanReport — {report.repo_id}</title></head>
<body>
<h1>Venruk ScanReport</h1>
<p>Grade: {s.get('grade')} | Score: {s.get('overall_score')}</p>
<pre>{json.dumps(report.to_dict(), indent=2)}</pre>
</body></html>"""


def _terminal(report: ScanReport) -> str:
    s = report.summary
    return (
        f"Venruk ScanReport [{report.profile.value}]\n"
        f"  Repo: {report.repo_id}\n"
        f"  Grade: {s.get('grade')}  Score: {s.get('overall_score')}\n"
        f"  Findings: {s.get('finding_count')}\n"
    )


def _sarif(report: ScanReport, *, project_root: Path | str | None) -> str:
    """SARIF via stored scan artifact — renderer performs no analysis."""
    if project_root is None:
        raise ValueError("SARIF export requires project_root to load canonical scan findings")
    from venruk.reports.sarif import generate_sarif_report
    from venruk.store import StoreFactory

    store = StoreFactory.resolve(project_root)
    scan = store.load_scan(report.scan_id) if report.scan_id else store.latest_scan()
    if scan is None:
        raise ValueError(f"No scan found for SARIF export: {report.scan_id}")
    return generate_sarif_report(scan)


def _pdf(report: ScanReport) -> bytes:
    """Minimal PDF export — text layout only, no analysis."""
    s = report.summary
    lines = [
        f"Venruk ScanReport ({report.profile.value})",
        f"Repository: {report.repo_id}",
        f"Grade: {s.get('grade', 'N/A')}  Score: {s.get('overall_score', 0)}",
        f"Findings: {s.get('finding_count', 0)}",
        f"Snapshot: {report.snapshot_id}",
    ]
    return _minimal_pdf("\n".join(lines))


def _minimal_pdf(text: str) -> bytes:
    """Build a minimal valid single-page PDF with Helvetica text."""
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").replace("\n", " | ")
    content = f"BT /F1 12 Tf 50 750 Td ({safe}) Tj ET"
    objects = [
        b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n",
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n",
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources<< /Font<< /F1 5 0 R >> >> >>endobj\n",
        f"4 0 obj<< /Length {len(content)} >>stream\n{content}\nendstream\nendobj\n".encode(),
        b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n",
    ]
    pdf = b"%PDF-1.4\n"
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf += obj
    xref_start = len(pdf)
    pdf += f"xref\n0 {len(offsets)}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        pdf += f"{off:010d} 00000 n \n".encode()
    pdf += f"trailer<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF".encode()
    return pdf
