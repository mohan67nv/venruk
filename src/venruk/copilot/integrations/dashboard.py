"""Dashboard integration — DASHBOARD renderer for GA-11 sync."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.copilot.compose.renderers import render
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import OutputFormat
from venruk.intelligence.context import IntelligenceContextProvider
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.store import StoreFactory


def ask_via_dashboard(query: str, project_root: str = ".") -> dict[str, Any]:
    """Return dashboard-ready JSON for SaaS UI widgets."""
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
        output_format=OutputFormat.DASHBOARD,
    )
    kernel.end_session(sid)

    payload = render(response, OutputFormat.DASHBOARD)
    if isinstance(payload, str):
        import json

        return json.loads(payload)
    return payload
