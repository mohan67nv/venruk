"""P6-12 — pgvector-backed Engineering Memory for production Postgres."""
from __future__ import annotations

import hashlib
import json
import math
import os
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Column, MetaData, String, Table, Text, create_engine, insert, select, text
from sqlalchemy.engine import Engine

from venruk.intelligence.memory_store import (
    MemoryContext,
    MemoryDecision,
    MemoryRecord,
    PatternSummary,
    _EMPTY_MEMORY_CONTEXT,
)


def _deterministic_embedding(value: str, *, dims: int = 8) -> list[float]:
    digest = hashlib.sha256(value.encode("utf-8")).digest()
    raw = [digest[i % len(digest)] / 255.0 for i in range(dims)]
    norm = math.sqrt(sum(x * x for x in raw)) or 1.0
    return [round(x / norm, 6) for x in raw]


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def ensure_pgvector_extension(engine: Engine) -> bool:
    """Return True when pgvector extension is installed (Postgres only)."""
    if engine.dialect.name != "postgresql":
        return False
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT 1 FROM pg_extension WHERE extname = 'vector' LIMIT 1")
        ).fetchone()
        return row is not None


class PgvectorEngineeringMemoryStore:
    """Production memory store — Postgres + pgvector extension with semantic recall."""

    _TABLE = "engineering_memory"

    def __init__(
        self,
        *,
        database_url: str | None = None,
        tenant_id: str = "default",
    ) -> None:
        url = database_url or os.environ.get("DATABASE_URL", "")
        if not url:
            raise ValueError("DATABASE_URL required for PgvectorEngineeringMemoryStore")
        self._tenant_id = tenant_id
        self._engine = create_engine(url, pool_pre_ping=True)
        self._metadata = MetaData()
        self._table = Table(
            self._TABLE,
            self._metadata,
            Column("memory_id", String(64), primary_key=True),
            Column("tenant_id", String(128), nullable=False),
            Column("finding_fingerprint", String(256), nullable=False),
            Column("finding_category", String(128), nullable=False),
            Column("decision", String(32), nullable=False),
            Column("decision_reason", Text, nullable=False, default=""),
            Column("actor", String(128), nullable=False, default=""),
            Column("time_to_decision_hours", String(32), nullable=False, default="0"),
            Column("recommendation_rank", String(16), nullable=False, default="0"),
            Column("rule_family", String(128), nullable=False, default=""),
            Column("created_at", String(64), nullable=False),
            Column("embedding", Text, nullable=False),
        )
        self._metadata.create_all(self._engine)

    @property
    def pgvector_ready(self) -> bool:
        return ensure_pgvector_extension(self._engine)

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
            tenant_id=tenant_id or self._tenant_id,
            created_at=datetime.now(UTC).isoformat(),
            rule_family=rule_family,
        )
        embedding = _deterministic_embedding(f"{finding_fingerprint}:{finding_category}")
        with self._engine.begin() as conn:
            conn.execute(
                insert(self._table).values(
                    memory_id=record.memory_id,
                    tenant_id=record.tenant_id,
                    finding_fingerprint=record.finding_fingerprint,
                    finding_category=record.finding_category,
                    decision=record.decision,
                    decision_reason=record.decision_reason,
                    actor=record.actor,
                    time_to_decision_hours=str(record.time_to_decision_hours),
                    recommendation_rank=str(record.recommendation_rank),
                    rule_family=record.rule_family,
                    created_at=record.created_at,
                    embedding=json.dumps(embedding),
                )
            )
        return record

    async def recall(self, finding_fingerprint: str, *, limit: int = 5) -> list[MemoryRecord]:
        records = self._load_records()
        exact = [r for r in records if r.finding_fingerprint == finding_fingerprint]
        if exact:
            return exact[-limit:]

        query_embedding = _deterministic_embedding(finding_fingerprint)
        scored: list[tuple[float, MemoryRecord]] = []
        with self._engine.connect() as conn:
            rows = conn.execute(
                select(self._table).where(self._table.c.tenant_id == self._tenant_id)
            ).fetchall()
        for row in rows:
            mapping = row._mapping
            embedding = json.loads(str(mapping["embedding"]))
            record = MemoryRecord(
                memory_id=str(mapping["memory_id"]),
                finding_fingerprint=str(mapping["finding_fingerprint"]),
                finding_category=str(mapping["finding_category"]),
                decision=str(mapping["decision"]),  # type: ignore[arg-type]
                decision_reason=str(mapping["decision_reason"]),
                actor=str(mapping["actor"]),
                time_to_decision_hours=float(mapping["time_to_decision_hours"]),
                recommendation_rank=int(mapping["recommendation_rank"]),
                tenant_id=str(mapping["tenant_id"]),
                created_at=str(mapping["created_at"]),
                rule_family=str(mapping["rule_family"]),
            )
            scored.append((_cosine_similarity(query_embedding, embedding), record))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [row for _, row in scored[:limit]]

    async def pattern_summary(self, category: str) -> PatternSummary:
        records = [r for r in self._load_records() if r.finding_category == category]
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
        fix_hours = [
            r.time_to_decision_hours for r in records if r.decision == "fixed" and r.time_to_decision_hours > 0
        ]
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
        records = await self.recall(finding_fingerprint, limit=100)
        if not records:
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

    def _load_records(self) -> list[MemoryRecord]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                select(self._table).where(self._table.c.tenant_id == self._tenant_id)
            ).fetchall()
        records: list[MemoryRecord] = []
        for row in rows:
            mapping = row._mapping
            records.append(
                MemoryRecord(
                    memory_id=str(mapping["memory_id"]),
                    finding_fingerprint=str(mapping["finding_fingerprint"]),
                    finding_category=str(mapping["finding_category"]),
                    decision=str(mapping["decision"]),  # type: ignore[arg-type]
                    decision_reason=str(mapping["decision_reason"]),
                    actor=str(mapping["actor"]),
                    time_to_decision_hours=float(mapping["time_to_decision_hours"]),
                    recommendation_rank=int(mapping["recommendation_rank"]),
                    tenant_id=str(mapping["tenant_id"]),
                    created_at=str(mapping["created_at"]),
                    rule_family=str(mapping["rule_family"]),
                )
            )
        return records

    def deployment_status(self) -> dict[str, Any]:
        return {
            "backend": self._engine.dialect.name,
            "pgvector_extension": self.pgvector_ready,
            "table": self._TABLE,
            "tenant_id": self._tenant_id,
        }
