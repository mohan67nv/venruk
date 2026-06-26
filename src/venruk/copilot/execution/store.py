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

    def append(self, execution: CopilotExecution) -> None:
        payload = {
            "execution_id": execution.execution_id,
            "session_id": execution.session_id,
            "summary": execution.summary(),
            "has_evidence": execution.response.has_evidence,
            "latency_ms": execution.timeline.latency_ms,
        }
        with open(self._path, "a") as f:
            f.write(json.dumps(payload, default=str) + "\n")

    def tail(self, n: int = 20) -> list[dict]:
        if not self._path.exists():
            return []
        lines = self._path.read_text().strip().splitlines()
        return [json.loads(line) for line in lines[-n:]]
