"""Response templates for PR, IDE, exec, and report formats."""
from __future__ import annotations

from typing import Any

from venruk.copilot.models import OutputFormat


def render_exec_summary(content: str, citations: tuple[str, ...]) -> str:
    cites = ", ".join(citations) if citations else "none"
    return f"## Executive Summary\n\n{content}\n\n**Evidence:** {cites}"


def render_architecture_report(content: str, metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "architecture_report",
        "version": "1.0",
        "summary": content,
        "components": metadata.get("components", []),
        "citations": metadata.get("citations", []),
    }


def render_security_report(content: str, metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "security_report",
        "version": "1.0",
        "findings_summary": content,
        "severity_counts": metadata.get("severity_counts", {}),
        "citations": metadata.get("citations", []),
    }


def render_root_cause_report(content: str, metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "root_cause_report",
        "version": "1.0",
        "analysis": content,
        "timeline_refs": metadata.get("timeline_refs", []),
        "citations": metadata.get("citations", []),
    }


TEMPLATE_RENDERERS = {
    OutputFormat.EXEC_SUMMARY: render_exec_summary,
    OutputFormat.ARCHITECTURE_REPORT: render_architecture_report,
    OutputFormat.SECURITY_REPORT: render_security_report,
    OutputFormat.ROOT_CAUSE_REPORT: render_root_cause_report,
}
