"""Scan Event Log — append-only Face persistence."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.contracts.events import FaceEvent


class ScanEventLog:
    """Append-only event log at .venruk/store/events.jsonl."""

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root).resolve() / ".venruk" / "store" / "events.jsonl"

    def append(self, event: FaceEvent) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event.to_dict()) + "\n")

    def list_recent(self, *, limit: int = 100) -> tuple[FaceEvent, ...]:
        if not self._path.exists():
            return ()
        lines = self._path.read_text(encoding="utf-8").splitlines()
        out: list[FaceEvent] = []
        for line in reversed(lines[-limit:]):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(FaceEvent.from_dict(json.loads(line)))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
        return tuple(out)
