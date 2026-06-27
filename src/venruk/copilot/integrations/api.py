"""Copilot REST integration."""
from __future__ import annotations

from typing import Any


def ask_via_api(query: str, project_root: str = ".") -> dict[str, Any]:
    from pathlib import Path

    from venruk.copilot.kernel import CopilotKernel
    from venruk.intelligence.context import IntelligenceContextProvider
    from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
    from venruk.store import StoreFactory

    root = Path(project_root)
    store = StoreFactory.resolve(root)
    load = IntelligenceContextProvider(store).load_latest()
    platform_result = None
    if load.ok and load.context is not None:
        platform_result = EngineeringIntelligencePlatform(context=load.context).analyze()

    kernel = CopilotKernel()
    sid = kernel.start_session(project_root=str(root))
    response = kernel.ask(query, platform_result, session_id=sid)
    kernel.end_session(sid)
    return {
        "answer": response.answer,
        "citations": list(response.citation_labels),
        "has_evidence": response.has_evidence,
        "confidence": response.confidence.score,
    }
