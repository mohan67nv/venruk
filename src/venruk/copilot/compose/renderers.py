"""Output renderers — platform owns presentation."""
from __future__ import annotations

import json
from typing import Any

from venruk.copilot.compose.models import CopilotResponse
from venruk.copilot.models import OutputFormat


def render_markdown(response: CopilotResponse) -> str:
    return response.answer


def render_json(response: CopilotResponse) -> dict[str, Any]:
    return {
        "answer": response.answer,
        "citations": list(response.citations),
        "has_evidence": response.has_evidence,
        "confidence": response.confidence.score,
    }


def render_cli(response: CopilotResponse) -> str:
    lines = [response.answer]
    if response.citations:
        lines.append(f"\nCitations: {', '.join(response.citations)}")
    return "\n".join(lines)


def render_ide(response: CopilotResponse) -> dict[str, Any]:
    return {"type": "venruk.copilot.response", "markdown": response.answer, "citations": list(response.citations)}


def render_pr(response: CopilotResponse) -> str:
    return f"**Venruk Copilot**\n\n{response.answer}\n\n_Evidence: {', '.join(response.citations) or 'none'}_"


def render_dashboard(response: CopilotResponse) -> dict[str, Any]:
    return render_json(response)


RENDERERS = {
    OutputFormat.MARKDOWN: render_markdown,
    OutputFormat.JSON: render_json,
    OutputFormat.CLI: render_cli,
    OutputFormat.IDE_OBJECT: render_ide,
    OutputFormat.PR_COMMENT: render_pr,
    OutputFormat.DASHBOARD: render_dashboard,
    OutputFormat.EXEC_SUMMARY: render_markdown,
}


def render(response: CopilotResponse, fmt: OutputFormat) -> str | dict[str, Any]:
    fn = RENDERERS.get(fmt, render_markdown)
    result = fn(response)
    if fmt == OutputFormat.JSON and isinstance(result, dict):
        return result
    if isinstance(result, dict):
        return json.dumps(result)
    return result
