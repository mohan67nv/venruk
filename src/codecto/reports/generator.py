"""
Report generator — unified facade.

Dispatches to the correct format-specific generator based on the requested
output format (json, sarif, markdown, html).
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from codecto.core.models import ScanResult

ReportFormat = Literal["json", "sarif", "markdown", "md", "html"]


def generate_report(
    result: ScanResult,
    format: ReportFormat = "json",
    output_path: Path | None = None,
) -> str:
    """
    Generate a report in the requested format.

    Args:
        result: Completed scan result.
        format: One of "json", "sarif", "markdown" / "md", "html".
        output_path: If provided, write the report to this file.
                     The file extension should match the format.

    Returns:
        Report content as a string.

    Raises:
        ValueError: If an unsupported format is requested.
    """
    fmt = format.lower().strip()

    if fmt == "json":
        from codecto.reports.json_report import generate_json_report
        return generate_json_report(result, output_path)

    elif fmt == "sarif":
        from codecto.reports.sarif import generate_sarif_report
        return generate_sarif_report(result, output_path)

    elif fmt in ("markdown", "md"):
        from codecto.reports.markdown import generate_markdown_report
        return generate_markdown_report(result, output_path)

    elif fmt == "html":
        from codecto.reports.html import generate_html_report
        return generate_html_report(result, output_path)

    else:
        raise ValueError(
            f"Unsupported report format: '{format}'. "
            "Choose from: json, sarif, markdown, html"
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
    }
    return mapping.get(ext, "json")
