"""CLI integration helper — CLI renderer."""
from __future__ import annotations

from pathlib import Path

from venruk.copilot.compose.renderers import render
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import OutputFormat
from venruk.intelligence.context import IntelligenceContextProvider
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.store import StoreFactory


def ask_via_cli(query: str, project_root: str = ".") -> str:
    """Non-interactive single-shot copilot for scripts and CI."""
    root = Path(project_root)
    store = StoreFactory.resolve(root)
    load = IntelligenceContextProvider(store).load_latest()
    platform_result = None
    if load.ok and load.context is not None:
        platform_result = EngineeringIntelligencePlatform(context=load.context).analyze()

    kernel = CopilotKernel()
    sid = kernel.start_session(project_root=str(root))
    response = kernel.ask(
        query,
        platform_result,
        session_id=sid,
        output_format=OutputFormat.CLI,
    )
    kernel.end_session(sid)

    rendered = render(response, OutputFormat.CLI)
    return rendered if isinstance(rendered, str) else str(rendered)
