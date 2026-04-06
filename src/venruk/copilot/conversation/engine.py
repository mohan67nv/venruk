"""ConversationEngine — blueprint entry surface (Part 3)."""
from __future__ import annotations

from typing import Any

from venruk.copilot.config import CopilotConfig
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import CopilotScope
from venruk.copilot.session.snapshot import ConversationSnapshot


class ConversationEngine:
    """Session-aware copilot — surfaces call receive() not kernel directly."""

    def __init__(self, kernel: CopilotKernel | None = None, config: CopilotConfig | None = None) -> None:
        self._kernel = kernel or CopilotKernel(config)

    def receive(
        self,
        query: str,
        session_id: str,
        platform_result: Any | None = None,
        *,
        scope: CopilotScope | None = None,
        **kwargs: Any,
    ):
        return self._kernel.ask(
            query,
            platform_result,
            session_id=session_id,
            scope=scope,
            **kwargs,
        )

    def start_session(self, **kwargs: Any) -> str:
        return self._kernel.start_session(**kwargs)

    def ask(self, session_id: str, query: str, platform_result: Any | None = None, **kwargs: Any):
        return self.receive(query, session_id, platform_result, **kwargs)

    def end_session(self, session_id: str) -> ConversationSnapshot:
        return self._kernel.end_session(session_id)
