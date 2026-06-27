"""Output renderers — platform owns presentation."""
from __future__ import annotations

import json
from typing import Any

from venruk.copilot.compose.models import CopilotResponse
from venruk.copilot.compose.templates import TEMPLATE_RENDERERS
from venruk.copilot.models import OutputFormat


def _cite_labels(response: CopilotResponse) -> list[str]:
    return list(response.citation_labels)


def render_markdown(response: CopilotResponse) -> str:
    return response.answer


def render_json(response: CopilotResponse) -> dict[str, Any]:
    return {
        "answer": response.answer,
        "citations": _cite_labels(response),
        "has_evidence": response.has_evidence,
        "confidence": response.confidence.score,
    }


def render_cli(response: CopilotResponse) -> str:
    lines = [response.answer]
    labels = _cite_labels(response)
    if labels:
        lines.append(f"\nCitations: {', '.join(labels)}")
    return "\n".join(lines)


def render_ide(response: CopilotResponse) -> dict[str, Any]:
    return {"type": "venruk.copilot.response", "markdown": response.answer, "citations": _cite_labels(response)}


def render_pr(response: CopilotResponse) -> str:
    labels = _cite_labels(response)
    return f"**Venruk Copilot**\n\n{response.answer}\n\n_Evidence: {', '.join(labels) or 'none'}_"


def render_dashboard(response: CopilotResponse) -> dict[str, Any]:
    return render_json(response)


def render_exec_summary(response: CopilotResponse) -> str:
    fn = TEMPLATE_RENDERERS[OutputFormat.EXEC_SUMMARY]
    return fn(response.answer, tuple(_cite_labels(response)))


def render_architecture_report(response: CopilotResponse) -> dict[str, Any]:
    fn = TEMPLATE_RENDERERS[OutputFormat.ARCHITECTURE_REPORT]
    return fn(response.answer, {"citations": _cite_labels(response)})


def render_security_report(response: CopilotResponse) -> dict[str, Any]:
    fn = TEMPLATE_RENDERERS[OutputFormat.SECURITY_REPORT]
    return fn(response.answer, {"citations": _cite_labels(response)})


def render_root_cause_report(response: CopilotResponse) -> dict[str, Any]:
    fn = TEMPLATE_RENDERERS[OutputFormat.ROOT_CAUSE_REPORT]
    return fn(response.answer, {"citations": _cite_labels(response)})


RENDERERS = {
    OutputFormat.MARKDOWN: render_markdown,
    OutputFormat.JSON: render_json,
    OutputFormat.CLI: render_cli,
    OutputFormat.IDE_OBJECT: render_ide,
    OutputFormat.PR_COMMENT: render_pr,
    OutputFormat.DASHBOARD: render_dashboard,
    OutputFormat.EXEC_SUMMARY: render_exec_summary,
    OutputFormat.ARCHITECTURE_REPORT: render_architecture_report,
    OutputFormat.SECURITY_REPORT: render_security_report,
    OutputFormat.ROOT_CAUSE_REPORT: render_root_cause_report,
}


def render(response: CopilotResponse, fmt: OutputFormat) -> str | dict[str, Any]:
    fn = RENDERERS.get(fmt, render_markdown)
    result = fn(response)
    if fmt == OutputFormat.JSON and isinstance(result, dict):
        return result
    if isinstance(result, dict):
        return result
    return result
