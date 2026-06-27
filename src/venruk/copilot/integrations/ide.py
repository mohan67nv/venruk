"""IDE extension integration contract — IDE_OBJECT renderer."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.copilot.compose.renderers import render
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import OutputFormat
from venruk.intelligence.context import IntelligenceContextProvider
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.store import StoreFactory


def ask_via_ide(query: str, project_root: str = ".", *, session_id: str | None = None) -> dict[str, Any]:
    """Return structured IDE payload for VS Code / JetBrains extensions."""
    root = Path(project_root)
    store = StoreFactory.resolve(root)
    load = IntelligenceContextProvider(store).load_latest()
    platform_result = None
    if load.ok and load.context is not None:
        platform_result = EngineeringIntelligencePlatform(context=load.context).analyze()

    kernel = CopilotKernel()
    sid = session_id or kernel.start_session(project_root=str(root))
    response = kernel.ask(
        query,
        platform_result,
        session_id=sid,
        output_format=OutputFormat.IDE_OBJECT,
    )
    if session_id is None:
        kernel.end_session(sid)

    payload = render(response, OutputFormat.IDE_OBJECT)
    if isinstance(payload, str):
        import json

        payload = json.loads(payload)
    return payload
