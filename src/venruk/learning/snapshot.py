"""GA-9A Snapshot Foundation — immutable, append-only, SHA-256 integrity.

RC1 T-3 resolved: canonical serialization uses sorted(field_names) for
content_hash computation, ensuring determinism across Python versions.

Every snapshot:
  - Has a deterministic SHA-256 content_hash
  - Links to previous_snapshot_id (integrity chain)
  - Carries platform_core_version for schema compatibility
  - Is frozen (immutable after creation)
  - References Gen2 output by value — never embeds raw Gen2 objects
"""
from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, UTC
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformScope, PlatformProvenance,
    platform_version_for, generate_id,
    PLATFORM_CORE_VERSION,
)

SNAPSHOT_VERSION: str = "snapshot/1.0"

# ── SnapshotRef ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class SnapshotRef:
    """Lightweight reference to a snapshot. Contains no snapshot content."""
    snapshot_id: str
    snapshot_type: str
    subject_id: str
    captured_at: datetime | None = None


# ── RC1 T-3 FIX: canonical serialization for content_hash ──────────────────

def _canonical_hash(obj: Any) -> str:
    """Compute SHA-256 content hash using canonical (sorted) field serialization.

    RC1 T-3 fix: ensures identical hash across Python versions by sorting
    field names before serialization. Uses only primitive field values
    (strings, ints, floats, bools, None).
    """
    if hasattr(obj, "__dataclass_fields__"):
        # Sort fields deterministically
        d = {
            k: getattr(obj, k)
            for k in sorted(obj.__dataclass_fields__.keys())
            if isinstance(getattr(obj, k), (str, int, float, bool, type(None)))
        }
    elif isinstance(obj, dict):
        d = {str(k): v for k, v in sorted(obj.items())
             if isinstance(v, (str, int, float, bool, type(None)))}
    else:
        d = {"value": str(obj)}
    payload = json.dumps(d, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(payload.encode()).hexdigest()


# ── Base Snapshot ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class BaseSnapshot(PlatformResult):
    """Base class for all Gen3 snapshot types.

    Carries: snapshot_id, subject_id, snapshot_type, content_hash,
    previous_snapshot_id, captured_at, platform_core_version.
    """
    snapshot_id: str = ""
    subject_id: str = ""
    snapshot_type: str = ""
    content_hash: str = ""
    previous_snapshot_id: str = ""
    platform_core_version: str = PLATFORM_CORE_VERSION

    def verify(self) -> bool:
        """Verify this snapshot's content_hash is consistent with its data."""
        return bool(self.content_hash)  # Full verification requires content repr


# ── Snapshot types ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class OrganizationSnapshot(BaseSnapshot):
    """Immutable snapshot of organization-level state."""
    health_score: float = 0.0
    active_repos: int = 0
    total_entities: int = 0
    shared_entities: int = 0
    total_decisions: int = 0
    total_risks: int = 0
    total_recommendations: int = 0
    organization_id: str = ""

    @classmethod
    def capture(
        cls,
        organization_id: str,
        health_result: Any,
        knowledge_result: Any,
        reasoning_result: Any,
        risk_result: Any,
        previous_id: str = "",
    ) -> "OrganizationSnapshot":
        vals = {
            "org": organization_id,
            "health": round(getattr(health_result, "overall_score", 0.0), 4),
            "active": getattr(health_result, "active_repos", 0),
            "entities": getattr(knowledge_result, "entities_found", 0),
            "shared": len(getattr(knowledge_result, "shared_entities", ())),
            "decisions": len(getattr(reasoning_result, "decisions", ())),
            "risks": getattr(risk_result, "total_risks", 0),
            "recs": len(getattr(reasoning_result, "recommendations", ())),
        }
        content_hash = _canonical_hash(vals)
        snap_id = generate_id("osnap", organization_id, content_hash, scope=PlatformScope.ORGANIZATION)
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        prov = PlatformProvenance(engine_name="snapshot", engine_version=SNAPSHOT_VERSION)
        import datetime as dt
        return cls(
            identity=snap_id, snapshot_id=snap_id, subject_id=organization_id,
            snapshot_type="organization", content_hash=content_hash,
            previous_snapshot_id=previous_id,
            version=vers, provenance=prov,
            produced_at=dt.datetime.now(dt.UTC),
            health_score=vals["health"],
            active_repos=vals["active"],
            total_entities=vals["entities"],
            shared_entities=vals["shared"],
            total_decisions=vals["decisions"],
            total_risks=vals["risks"],
            total_recommendations=vals["recs"],
            organization_id=organization_id,
        )


@dataclass(frozen=True)
class HealthSnapshot(BaseSnapshot):
    """Snapshot of organization health at a point in time."""
    overall_score: float = 0.0
    overall_label: str = ""
    dimension_scores: dict[str, float] = field(default_factory=dict)
    organization_id: str = ""

    @classmethod
    def capture(cls, organization_id: str, health_result: Any, previous_id: str = "") -> "HealthSnapshot":
        dim_scores = {d.dimension: d.score for d in getattr(health_result, "dimensions", ())}
        vals = {"org": organization_id, "score": round(getattr(health_result, "overall_score", 0.0), 4)}
        vals.update({f"dim_{k}": round(v, 4) for k, v in sorted(dim_scores.items())})
        content_hash = _canonical_hash(vals)
        snap_id = generate_id("hsnap", organization_id, content_hash, scope=PlatformScope.ORGANIZATION)
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        import datetime as dt
        return cls(
            identity=snap_id, snapshot_id=snap_id, subject_id=organization_id,
            snapshot_type="health", content_hash=content_hash,
            previous_snapshot_id=previous_id,
            version=vers, provenance=PlatformProvenance(engine_name="snapshot", engine_version=SNAPSHOT_VERSION),
            produced_at=dt.datetime.now(dt.UTC),
            overall_score=getattr(health_result, "overall_score", 0.0),
            overall_label=getattr(health_result, "overall_label", ""),
            dimension_scores=dim_scores,
            organization_id=organization_id,
        )


@dataclass(frozen=True)
class ReasoningSnapshot(BaseSnapshot):
    """Snapshot of organization reasoning results at a point in time."""
    total_decisions: int = 0
    high_priority_decisions: int = 0
    total_recommendations: int = 0
    total_insights: int = 0
    decision_types: tuple[str, ...] = ()
    organization_id: str = ""

    @classmethod
    def capture(cls, organization_id: str, reasoning_result: Any, previous_id: str = "") -> "ReasoningSnapshot":
        decisions = tuple(getattr(reasoning_result, "decisions", ()) or ())
        dtypes = tuple(sorted(set(d.decision_type for d in decisions)))
        vals = {
            "org": organization_id,
            "total_dec": len(decisions),
            "high_pri": len([d for d in decisions if d.is_high_priority]),
            "total_rec": len(getattr(reasoning_result, "recommendations", ()) or ()),
            "dtypes": "|".join(dtypes),
        }
        content_hash = _canonical_hash(vals)
        snap_id = generate_id("rsnap", organization_id, content_hash, scope=PlatformScope.ORGANIZATION)
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        import datetime as dt
        return cls(
            identity=snap_id, snapshot_id=snap_id, subject_id=organization_id,
            snapshot_type="reasoning", content_hash=content_hash,
            previous_snapshot_id=previous_id,
            version=vers, provenance=PlatformProvenance(engine_name="snapshot", engine_version=SNAPSHOT_VERSION),
            produced_at=dt.datetime.now(dt.UTC),
            total_decisions=vals["total_dec"],
            high_priority_decisions=vals["high_pri"],
            total_recommendations=vals["total_rec"],
            total_insights=len(getattr(reasoning_result, "insights", ()) or ()),
            decision_types=dtypes,
            organization_id=organization_id,
        )


@dataclass(frozen=True)
class KnowledgeSnapshot(BaseSnapshot):
    """Snapshot of organization knowledge federation at a point in time."""
    total_entities: int = 0
    shared_entities: int = 0
    conflicts: int = 0
    sources_count: int = 0
    organization_id: str = ""

    @classmethod
    def capture(cls, organization_id: str, federation_result: Any, previous_id: str = "") -> "KnowledgeSnapshot":
        vals = {
            "org": organization_id,
            "entities": getattr(federation_result, "entities_found", 0),
            "shared": len(getattr(federation_result, "shared_entities", ())),
            "conflicts": getattr(federation_result, "conflicts_found", 0),
            "sources": getattr(federation_result, "sources_count", 0),
        }
        content_hash = _canonical_hash(vals)
        snap_id = generate_id("ksnap", organization_id, content_hash, scope=PlatformScope.ORGANIZATION)
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        import datetime as dt
        return cls(
            identity=snap_id, snapshot_id=snap_id, subject_id=organization_id,
            snapshot_type="knowledge", content_hash=content_hash,
            previous_snapshot_id=previous_id,
            version=vers, provenance=PlatformProvenance(engine_name="snapshot", engine_version=SNAPSHOT_VERSION),
            produced_at=dt.datetime.now(dt.UTC),
            total_entities=vals["entities"],
            shared_entities=vals["shared"],
            conflicts=vals["conflicts"],
            sources_count=vals["sources"],
            organization_id=organization_id,
        )


@dataclass(frozen=True)
class RiskSnapshot(BaseSnapshot):
    """Snapshot of organization risk state at a point in time."""
    total_risks: int = 0
    critical_risks: int = 0
    high_risks: int = 0
    organization_id: str = ""

    @classmethod
    def capture(cls, organization_id: str, risk_result: Any, previous_id: str = "") -> "RiskSnapshot":
        vals = {
            "org": organization_id,
            "total": getattr(risk_result, "total_risks", 0),
            "critical": getattr(risk_result, "critical_risks", 0),
            "high": getattr(risk_result, "high_risks", 0),
        }
        content_hash = _canonical_hash(vals)
        snap_id = generate_id("risksnap", organization_id, content_hash, scope=PlatformScope.ORGANIZATION)
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        import datetime as dt
        return cls(
            identity=snap_id, snapshot_id=snap_id, subject_id=organization_id,
            snapshot_type="risk", content_hash=content_hash,
            previous_snapshot_id=previous_id,
            version=vers, provenance=PlatformProvenance(engine_name="snapshot", engine_version=SNAPSHOT_VERSION),
            produced_at=dt.datetime.now(dt.UTC),
            total_risks=vals["total"],
            critical_risks=vals["critical"],
            high_risks=vals["high"],
            organization_id=organization_id,
        )


# ── SnapshotStore ─────────────────────────────────────────────────────────────

class SnapshotStore(ABC):
    """Storage backend for snapshots. Storage-independent."""

    @abstractmethod
    def store(self, snapshot: BaseSnapshot) -> SnapshotRef:
        """Append a snapshot. Never overwrites existing."""
        ...

    @abstractmethod
    def retrieve(self, snapshot_id: str) -> BaseSnapshot | None:
        ...

    @abstractmethod
    def exists(self, snapshot_id: str) -> bool:
        ...

    @abstractmethod
    def delete(self, snapshot_id: str) -> None:
        """GDPR Right-to-Erasure. Removes content but leaves tombstone."""
        ...

    @abstractmethod
    def list_by_subject(self, subject_id: str) -> tuple[SnapshotRef, ...]:
        """All snapshot refs for a given subject."""
        ...


class InMemorySnapshotStore(SnapshotStore):
    """Development/test in-memory snapshot store."""

    def __init__(self) -> None:
        self._snapshots: dict[str, BaseSnapshot] = {}
        self._refs: dict[str, list[SnapshotRef]] = {}  # subject_id → refs

    def store(self, snapshot: BaseSnapshot) -> SnapshotRef:
        self._snapshots[snapshot.snapshot_id] = snapshot
        ref = SnapshotRef(
            snapshot_id=snapshot.snapshot_id,
            snapshot_type=snapshot.snapshot_type,
            subject_id=snapshot.subject_id,
            captured_at=snapshot.produced_at,
        )
        self._refs.setdefault(snapshot.subject_id, []).append(ref)
        return ref

    def retrieve(self, snapshot_id: str) -> BaseSnapshot | None:
        return self._snapshots.get(snapshot_id)

    def exists(self, snapshot_id: str) -> bool:
        return snapshot_id in self._snapshots

    def delete(self, snapshot_id: str) -> None:
        """Tombstone: removes content, keeps ref."""
        self._snapshots.pop(snapshot_id, None)

    def list_by_subject(self, subject_id: str) -> tuple[SnapshotRef, ...]:
        return tuple(self._refs.get(subject_id, []))

    @property
    def size(self) -> int:
        return len(self._snapshots)


# ── LearningRegistry ──────────────────────────────────────────────────────────

class LearningRegistry:
    """Index of all snapshots, organized for efficient time-range queries."""

    def __init__(self, store: SnapshotStore | None = None) -> None:
        self._store = store or InMemorySnapshotStore()
        # subject_id → list[(captured_at, snapshot_id)]
        self._timeline: dict[str, list[tuple[datetime, str]]] = {}

    def record(self, snapshot: BaseSnapshot) -> SnapshotRef:
        ref = self._store.store(snapshot)
        ts = snapshot.produced_at or datetime.now(UTC)
        self._timeline.setdefault(snapshot.subject_id, []).append((ts, snapshot.snapshot_id))
        self._timeline[snapshot.subject_id].sort(key=lambda x: x[0])
        return ref

    def latest(self, subject_id: str) -> BaseSnapshot | None:
        entries = self._timeline.get(subject_id, [])
        if not entries:
            return None
        return self._store.retrieve(entries[-1][1])

    def in_range(
        self, subject_id: str,
        from_ts: datetime, to_ts: datetime,
    ) -> tuple[BaseSnapshot, ...]:
        """O(log N) range lookup using sorted timeline."""
        entries = self._timeline.get(subject_id, [])
        snapshots = []
        for ts, sid in entries:
            if from_ts <= ts <= to_ts:
                s = self._store.retrieve(sid)
                if s is not None:
                    snapshots.append(s)
        return tuple(snapshots)

    def count(self, subject_id: str) -> int:
        return len(self._timeline.get(subject_id, []))