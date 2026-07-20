"""Memory update binding — OutcomeRecord → ENG-0004 Engineering Memory (L1)."""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.intelligence.memory_store import MemoryDecision, MemoryRecord
from venruk.product.learning.models import OutcomeRecord

_FINAL_TO_DECISION: dict[str, MemoryDecision] = {
    "merged": "fixed",
    "improvement": "fixed",
    "rejected": "suppressed",
    "rollback": "deferred",
    "regression": "deferred",
    "deferred": "deferred",
    "false_positive": "marked_fp",
}


def repo_fingerprint(repository: str, issue_type: str, root_cause_ref: str) -> str:
    """ENG-0109-style repo fingerprint for outcome clustering."""
    raw = f"{repository}|{issue_type}|{root_cause_ref}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


class MemoryUpdateService:
    """Sync write path to ``engineering_memory.jsonl`` (FastAPI-safe)."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._memory_path = self._root / ".venruk" / "store" / "engineering_memory.jsonl"

    @property
    def memory_path(self) -> Path:
        return self._memory_path

    def apply(self, outcome: OutcomeRecord, *, actor: str = "olp") -> tuple[str, str]:
        """Write outcome to Engineering Memory; return (memory_id, fingerprint)."""
        fingerprint = repo_fingerprint(
            outcome.repository or outcome.organization,
            outcome.issue_type,
            outcome.root_cause_ref or outcome.outcome_id,
        )
        decision = _FINAL_TO_DECISION.get(outcome.final_outcome, "deferred")
        record = MemoryRecord(
            memory_id=f"mem-{uuid.uuid4().hex[:12]}",
            finding_fingerprint=fingerprint,
            finding_category=outcome.issue_type or "learning",
            decision=decision,
            decision_reason=f"OLP {outcome.source}: {outcome.final_outcome or outcome.fix_strategy}",
            actor=actor,
            time_to_decision_hours=0.0,
            recommendation_rank=1,
            tenant_id=outcome.organization,
            created_at=datetime.now(UTC).isoformat(),
            rule_family=f"product.learning.{outcome.source}",
        )
        self._memory_path.parent.mkdir(parents=True, exist_ok=True)
        with self._memory_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record.to_dict()) + "\n")
        return record.memory_id, fingerprint

    def memory_count(self) -> int:
        if not self._memory_path.exists():
            return 0
        return sum(1 for line in self._memory_path.read_text().splitlines() if line.strip())
