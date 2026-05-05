"""GA-9A Timeline Engine — time-ordered event sequences."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, UTC
from enum import Enum
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformScope, PlatformProvenance,
    platform_version_for, generate_id,
)
from venruk.learning.snapshot import SnapshotRef, SNAPSHOT_VERSION


class EventType(str, Enum):
    SNAPSHOT = "snapshot"
    HEALTH_CHANGE = "health_change"
    RECOMMENDATION_OUTCOME = "recommendation_outcome"
    STATUS_CHANGE = "status_change"
    CHECKPOINT = "checkpoint"
    PATTERN_DETECTED = "pattern_detected"
    TREND_DETECTED = "trend_detected"


@dataclass(frozen=True)
class TimelineEvent(PlatformResult):
    """Immutable record of something that changed at a point in time."""
    event_id: str = ""
    subject_id: str = ""
    event_type: str = EventType.SNAPSHOT.value
    occurred_at: datetime | None = None
    description: str = ""
    snapshot_ref: SnapshotRef | None = None
    metadata: dict[str, str] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        subject_id: str,
        event_type: EventType,
        description: str,
        snapshot_ref: SnapshotRef | None = None,
        occurred_at: datetime | None = None,
        metadata: dict[str, str] | None = None,
    ) -> "TimelineEvent":
        import datetime as dt
        ts = occurred_at or dt.datetime.now(dt.UTC)
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        eid = generate_id("tevt", subject_id, event_type.value, str(ts.isoformat()), scope=PlatformScope.ORGANIZATION)
        return cls(
            identity=eid, event_id=eid,
            subject_id=subject_id, event_type=event_type.value,
            occurred_at=ts, description=description,
            snapshot_ref=snapshot_ref,
            metadata=metadata or {},
            version=vers,
            provenance=PlatformProvenance(engine_name="timeline", engine_version=SNAPSHOT_VERSION),
        )


@dataclass(frozen=True)
class Timeline(PlatformResult):
    """Ordered sequence of events for one subject."""
    subject_id: str = ""
    events: tuple[TimelineEvent, ...] = ()
    first_event_at: datetime | None = None
    last_event_at: datetime | None = None

    @classmethod
    def build(cls, subject_id: str, events: tuple[TimelineEvent, ...]) -> "Timeline":
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        sorted_events = tuple(sorted(events, key=lambda e: e.occurred_at or datetime.min))
        return cls(
            identity=generate_id("tl", subject_id, scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id,
            events=sorted_events,
            first_event_at=sorted_events[0].occurred_at if sorted_events else None,
            last_event_at=sorted_events[-1].occurred_at if sorted_events else None,
            version=vers,
            provenance=PlatformProvenance(engine_name="timeline", engine_version=SNAPSHOT_VERSION),
        )

    @property
    def is_empty(self) -> bool:
        return len(self.events) == 0

    @property
    def event_count(self) -> int:
        return len(self.events)


class TimelineIndex:
    """O(log N) index for timeline event lookups."""

    def __init__(self) -> None:
        # subject_id → sorted list[(occurred_at, event)]
        self._events: dict[str, list[tuple[datetime, TimelineEvent]]] = {}

    def add(self, event: TimelineEvent) -> None:
        ts = event.occurred_at or datetime.now(UTC)
        self._events.setdefault(event.subject_id, []).append((ts, event))
        self._events[event.subject_id].sort(key=lambda x: x[0])

    def lookup_range(
        self,
        subject_id: str,
        from_ts: datetime,
        to_ts: datetime,
    ) -> tuple[TimelineEvent, ...]:
        entries = self._events.get(subject_id, [])
        return tuple(e for ts, e in entries if from_ts <= ts <= to_ts)

    def all_events(self, subject_id: str) -> tuple[TimelineEvent, ...]:
        return tuple(e for _, e in self._events.get(subject_id, []))

    def timeline(self, subject_id: str) -> Timeline:
        return Timeline.build(subject_id, self.all_events(subject_id))


# ── Missing timeline types ─────────────────────────────────────────────────

@dataclass(frozen=True)
class TimelineRange(PlatformResult):
    """A named time range within a timeline."""
    subject_id: str = ""
    name: str = ""
    from_ts: datetime | None = None
    to_ts: datetime | None = None
    event_count: int = 0


@dataclass(frozen=True)
class TimelineQuery(PlatformResult):
    """A query specification for the timeline index."""
    subject_id: str = ""
    from_ts: datetime | None = None
    to_ts: datetime | None = None
    event_types: tuple[str, ...] = ()
    limit: int = 100

    def matches(self, event: "TimelineEvent") -> bool:
        ts = event.occurred_at
        if self.from_ts and ts and ts < self.from_ts:
            return False
        if self.to_ts and ts and ts > self.to_ts:
            return False
        if self.event_types and event.event_type not in self.event_types:
            return False
        return True


@dataclass(frozen=True)
class TimelineReplay(PlatformResult):
    """Result of replaying a timeline up to a specific timestamp."""
    subject_id: str = ""
    replay_at: datetime | None = None
    events_replayed: int = 0
    snapshot_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Checkpoint(PlatformResult):
    """A named, manually-tagged snapshot for rollback or audit."""
    subject_id: str = ""
    name: str = ""
    snapshot_id: str = ""
    created_at: datetime | None = None
    description: str = ""

    @classmethod
    def build(cls, subject_id: str, name: str, snapshot_id: str, description: str = "") -> "Checkpoint":
        import datetime as dt
        from venruk.platform import platform_version_for, generate_id, PlatformScope, PlatformProvenance
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        return cls(
            identity=generate_id("ckpt", subject_id, name, scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, name=name, snapshot_id=snapshot_id,
            created_at=dt.datetime.now(dt.UTC), description=description,
            version=vers, provenance=PlatformProvenance(engine_name="timeline", engine_version=SNAPSHOT_VERSION),
        )


@dataclass(frozen=True)
class Epoch(PlatformResult):
    """A named time period for grouping timeline analysis."""
    subject_id: str = ""
    name: str = ""
    start_at: datetime | None = None
    end_at: datetime | None = None
    snapshot_ids: tuple[str, ...] = ()

    @classmethod
    def build(cls, subject_id: str, name: str, start_at: datetime, end_at: datetime) -> "Epoch":
        from venruk.platform import platform_version_for, generate_id, PlatformScope, PlatformProvenance
        vers = platform_version_for("learning", SNAPSHOT_VERSION)
        return cls(
            identity=generate_id("epoch", subject_id, name, scope=PlatformScope.ORGANIZATION),
            subject_id=subject_id, name=name, start_at=start_at, end_at=end_at,
            version=vers, provenance=PlatformProvenance(engine_name="timeline", engine_version=SNAPSHOT_VERSION),
        )


@dataclass(frozen=True)
class Period(PlatformResult):
    """A computed range between two snapshots for delta analysis."""
    subject_id: str = ""
    from_snapshot_id: str = ""
    to_snapshot_id: str = ""
    duration_days: float = 0.0