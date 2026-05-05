"""Audit replay for copilot executions."""
from __future__ import annotations

from venruk.copilot.execution.record import CopilotExecution
from venruk.copilot.execution.store import ExecutionStore


class ConversationReplay:
    """Replay prior copilot executions for audit."""

    def __init__(self, store: ExecutionStore | None = None) -> None:
        self._store = store or ExecutionStore()

    def replay_execution(self, execution_id: str) -> CopilotExecution | None:
        return self._store.get(execution_id)

    def replay_session(self, session_id: str, *, limit: int = 50) -> list[CopilotExecution]:
        return self._store.list_for_session(session_id, limit=limit)
