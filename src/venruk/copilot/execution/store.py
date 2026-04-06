"""Append-only execution store."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from venruk.copilot.execution.record import CopilotExecution


class ExecutionStore:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path or Path(".venruk/store/copilot_executions.jsonl")
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, CopilotExecution] = {}

    def append(self, execution: CopilotExecution) -> None:
        self._cache[execution.execution_id] = execution
        with open(self._path, "a") as f:
            f.write(json.dumps(execution.to_dict(), default=str) + "\n")

    def get(self, execution_id: str) -> CopilotExecution | None:
        return self._cache.get(execution_id)

    def list_for_session(self, session_id: str, *, limit: int = 50) -> list[CopilotExecution]:
        items = [e for e in self._cache.values() if e.session_id == session_id]
        return items[-limit:]

    def tail(self, n: int = 20) -> list[dict]:
        if not self._path.exists():
            return []
        lines = self._path.read_text().strip().splitlines()
        return [json.loads(line) for line in lines[-n:]]
