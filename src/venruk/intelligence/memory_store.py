"""
Y32 — Filesystem-backed Engineering Memory with Decision Queue enrichment.

Upgrade path:
- Today: JSON files keyed by fingerprint primary hash
- Gen5: replace with pgvector PostgreSQL for semantic recall (cosine similarity)
- Gen9: fleet-wide aggregation for pattern_summary

Decision Queue enrichment adds memory_context to each item:
{
    "times_seen": 47,
    "fixed": 43,
    "accepted_risk": 4,
    "avg_fix_hours": 3.2,
    "fleet_fix_rate": 0.91,
    "note": "pattern note from historical decisions"
}
"""
from __future__ import annotations

import json
import threading
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal


MemoryDecision = Literal["fixed", "suppressed", "accepted_risk", "marked_fp", "deferred", "auto_remediated"]


@dataclass
class MemoryRecord:
    memory_id: str
    finding_fingerprint: str
    finding_category: str
    decision: MemoryDecision
    decision_reason: str
    actor: str
    time_to_decision_hours: float
    recommendation_rank: int
    tenant_id: str
    created_at: str
    rule_family: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "memory_id": self.memory_id,
            "finding_fingerprint": self.finding_fingerprint,
            "finding_category": self.finding_category,
            "decision": self.decision,
            "decision_reason": self.decision_reason,
            "actor": self.actor,
            "time_to_decision_hours": self.time_to_decision_hours,
            "recommendation_rank": self.recommendation_rank,
            "tenant_id": self.tenant_id,
            "created_at": self.created_at,
            "rule_family": self.rule_family,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MemoryRecord:
        return cls(
            memory_id=str(data["memory_id"]),
            finding_fingerprint=str(data["finding_fingerprint"]),
            finding_category=str(data.get("finding_category", "")),
            decision=str(data.get("decision", "deferred")),  # type: ignore[arg-type]
            decision_reason=str(data.get("decision_reason", "")),
            actor=str(data.get("actor", "")),
            time_to_decision_hours=float(data.get("time_to_decision_hours", 0.0)),
            recommendation_rank=int(data.get("recommendation_rank", 0)),
            tenant_id=str(data.get("tenant_id", "default")),
            created_at=str(data.get("created_at", "")),
            rule_family=str(data.get("rule_family", "")),
        )


@dataclass(frozen=True)
class PatternSummary:
    """Aggregate stats for a finding category across all memories."""

    category: str
    times_seen: int
    fixed: int
    accepted_risk: int
    suppressed: int
    deferred: int
    avg_fix_hours: float
    fleet_fix_rate: float
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "times_seen": self.times_seen,
            "fixed": self.fixed,
            "accepted_risk": self.accepted_risk,
            "suppressed": self.suppressed,
            "deferred": self.deferred,
            "avg_fix_hours": self.avg_fix_hours,
            "fleet_fix_rate": self.fleet_fix_rate,
            "note": self.note,
        }


@dataclass(frozen=True)
class MemoryContext:
    """Memory enrichment block added to each DecisionQueueItem."""

    times_seen: int
    fixed: int
    accepted_risk: int
    avg_fix_hours: float
    fleet_fix_rate: float
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "times_seen": self.times_seen,
            "fixed": self.fixed,
            "accepted_risk": self.accepted_risk,
            "avg_fix_hours": self.avg_fix_hours,
            "fleet_fix_rate": self.fleet_fix_rate,
            "note": self.note,
        }


_EMPTY_MEMORY_CONTEXT = MemoryContext(
    times_seen=0,
    fixed=0,
    accepted_risk=0,
    avg_fix_hours=0.0,
    fleet_fix_rate=0.0,
    note="No historical data for this finding pattern.",
)


class EngineeringMemoryStore:
    """
    Filesystem-backed semantic recall store.

    Gen5 upgrade: replace with pgvector PostgreSQL.
    Entries keyed by finding_fingerprint (primary hash).
    """

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root).resolve() / ".venruk" / "store" / "engineering_memory.jsonl"
        self._lock = threading.Lock()

    async def add_memory(
        self,
        *,
        finding_fingerprint: str,
        finding_category: str,
        decision: MemoryDecision,
        decision_reason: str,
        actor: str,
        time_to_decision_hours: float,
        recommendation_rank: int,
        tenant_id: str = "default",
        rule_family: str = "",
    ) -> MemoryRecord:
        record = MemoryRecord(
            memory_id=f"mem-{uuid.uuid4().hex[:12]}",
            finding_fingerprint=finding_fingerprint,
            finding_category=finding_category,
            decision=decision,
            decision_reason=decision_reason,
            actor=actor,
            time_to_decision_hours=time_to_decision_hours,
            recommendation_rank=recommendation_rank,
            tenant_id=tenant_id,
            created_at=datetime.now(UTC).isoformat(),
            rule_family=rule_family,
        )
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self._path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(record.to_dict()) + "\n")
        return record

    async def recall(
        self,
        finding_fingerprint: str,
        *,
        limit: int = 5,
    ) -> list[MemoryRecord]:
        """
        Return most recent memory records matching this fingerprint.

        Gen5: replace linear scan with pgvector ANN (cosine similarity).
        """
        return [
            r
            for r in self._load_all()
            if r.finding_fingerprint == finding_fingerprint
        ][-limit:]

    async def pattern_summary(self, category: str) -> PatternSummary:
        records = [r for r in self._load_all() if r.finding_category == category]
        total = len(records)
        if total == 0:
            return PatternSummary(
                category=category,
                times_seen=0,
                fixed=0,
                accepted_risk=0,
                suppressed=0,
                deferred=0,
                avg_fix_hours=0.0,
                fleet_fix_rate=0.0,
                note="No memory records for this category.",
            )
        fixed = sum(1 for r in records if r.decision == "fixed")
        accepted = sum(1 for r in records if r.decision == "accepted_risk")
        suppressed = sum(1 for r in records if r.decision == "suppressed")
        deferred = sum(1 for r in records if r.decision == "deferred")
        fix_hours = [r.time_to_decision_hours for r in records if r.decision == "fixed" and r.time_to_decision_hours > 0]
        avg_fix = sum(fix_hours) / len(fix_hours) if fix_hours else 0.0
        return PatternSummary(
            category=category,
            times_seen=total,
            fixed=fixed,
            accepted_risk=accepted,
            suppressed=suppressed,
            deferred=deferred,
            avg_fix_hours=round(avg_fix, 1),
            fleet_fix_rate=round(fixed / total, 3) if total else 0.0,
            note="",
        )

    async def get_memory_context(self, finding_fingerprint: str, category: str) -> MemoryContext:
        """Return memory_context block for Decision Queue enrichment."""
        records = await self.recall(finding_fingerprint, limit=100)
        if not records:
            # Try category-level pattern instead
            summary = await self.pattern_summary(category)
            if summary.times_seen == 0:
                return _EMPTY_MEMORY_CONTEXT
            return MemoryContext(
                times_seen=summary.times_seen,
                fixed=summary.fixed,
                accepted_risk=summary.accepted_risk,
                avg_fix_hours=summary.avg_fix_hours,
                fleet_fix_rate=summary.fleet_fix_rate,
                note=f"Based on {summary.times_seen} records for category '{category}'.",
            )
        total = len(records)
        fixed = sum(1 for r in records if r.decision == "fixed")
        accepted = sum(1 for r in records if r.decision == "accepted_risk")
        fix_hours = [r.time_to_decision_hours for r in records if r.decision == "fixed" and r.time_to_decision_hours > 0]
        avg_fix = round(sum(fix_hours) / len(fix_hours), 1) if fix_hours else 0.0
        return MemoryContext(
            times_seen=total,
            fixed=fixed,
            accepted_risk=accepted,
            avg_fix_hours=avg_fix,
            fleet_fix_rate=round(fixed / total, 3) if total else 0.0,
            note="",
        )

    def _load_all(self) -> list[MemoryRecord]:
        if not self._path.exists():
            return []
        records: list[MemoryRecord] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                records.append(MemoryRecord.from_dict(json.loads(line)))
            except (json.JSONDecodeError, KeyError):
                continue
        return records
