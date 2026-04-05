"""TF-6 AIDecisionRecord — audit every model call."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AIDecisionRecord:
    actor: str
    model_provider: str
    query: str
    has_evidence: bool
    citation_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))


def _default_log_path() -> Path:
    return Path(".venruk") / "store" / "ai_decisions.jsonl"


def record_ai_decision(record: AIDecisionRecord, log_path: Path | None = None) -> None:
    path = log_path or _default_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(asdict(record), default=str) + "\n")
