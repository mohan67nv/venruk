"""GA-9 Learning Session — tracks execution context, metrics, and diagnostics."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, UTC
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformMetrics, PlatformDiagnostics,
    PlatformScope, PlatformProvenance, platform_version_for, generate_id,
)
from venruk.learning.snapshot import SNAPSHOT_VERSION, SnapshotRef


SESSION_VERSION: str = "learning-session/1.0"


@dataclass(frozen=True)
class LearningSessionContext(PlatformResult):
    """Context provided to a learning session at start time.

    Carries the organization_id, scope, and optional configuration
    that governs this session's behavior. Immutable — set at creation.
    """
    organization_id: str = ""
    scope: str = PlatformScope.ORGANIZATION.value
    max_snapshots: int = 0    # 0 = unlimited
    dry_run: bool = False
    session_label: str = ""   # human-readable label for audit

    @classmethod
    def build(
        cls,
        organization_id: str,
        session_label: str = "",
        max_snapshots: int = 0,
        dry_run: bool = False,
    ) -> "LearningSessionContext":
        vers = platform_version_for("learning", SESSION_VERSION)
        return cls(
            identity=generate_id("sctx", organization_id, session_label, scope=PlatformScope.ORGANIZATION),
            organization_id=organization_id,
            session_label=session_label,
            max_snapshots=max_snapshots,
            dry_run=dry_run,
            version=vers,
            provenance=PlatformProvenance(engine_name="learning-session", engine_version=SESSION_VERSION),
        )


@dataclass(frozen=True)
class LearningSessionMetrics(PlatformMetrics):
    """Metrics from a single learning session."""
    snapshots_captured: int = 0
    patterns_detected: int = 0
    trends_computed: int = 0
    outcomes_tracked: int = 0
    evidence_nodes_created: int = 0


@dataclass(frozen=True)
class LearningSessionDiagnostics(PlatformDiagnostics):
    """Diagnostics from a single learning session."""
    organization_id: str = ""
    session_id: str = ""
    gen2_available: bool = True
    snapshot_store_available: bool = True


@dataclass(frozen=True)
class LearningSessionResult(PlatformResult):
    """Immutable result of a completed learning session."""
    session_id: str = ""
    organization_id: str = ""
    started_at: datetime | None = None
    finished_at: datetime | None = None
    snapshot_refs: tuple[SnapshotRef, ...] = ()
    patterns_detected: int = 0
    trends_computed: int = 0
    outcomes_tracked: int = 0

    @property
    def duration_ms(self) -> float:
        if self.started_at and self.finished_at:
            return (self.finished_at - self.started_at).total_seconds() * 1000
        return 0.0

    @property
    def is_empty(self) -> bool:
        return len(self.snapshot_refs) == 0


class LearningSession:
    """Tracks the execution of a learning analysis session.

    A session groups a set of learning operations (snapshot capture,
    pattern detection, trend computation) into a single auditable unit.

    Sessions are immutable after completion — call finish() to seal.
    """

    def __init__(self, organization_id: str, session_id: str | None = None) -> None:
        self._org_id = organization_id
        self._session_id = session_id or generate_id("sess", organization_id, str(datetime.now(UTC).isoformat()), scope=PlatformScope.ORGANIZATION)
        self._started_at = datetime.now(UTC)
        self._finished_at: datetime | None = None
        self._snapshot_refs: list[SnapshotRef] = []
        self._patterns_detected = 0
        self._trends_computed = 0
        self._outcomes_tracked = 0
        self._sealed = False

    @property
    def session_id(self) -> str:
        return self._session_id

    def record_snapshot(self, ref: SnapshotRef) -> None:
        if not self._sealed:
            self._snapshot_refs.append(ref)

    def record_patterns(self, count: int) -> None:
        if not self._sealed:
            self._patterns_detected += count

    def record_trends(self, count: int) -> None:
        if not self._sealed:
            self._trends_computed += count

    def record_outcomes(self, count: int) -> None:
        if not self._sealed:
            self._outcomes_tracked += count

    def finish(self) -> LearningSessionResult:
        """Seal and return the immutable session result."""
        self._finished_at = datetime.now(UTC)
        self._sealed = True
        vers = platform_version_for("learning", SESSION_VERSION)
        prov = PlatformProvenance(engine_name="learning-session", engine_version=SESSION_VERSION)
        return LearningSessionResult(
            identity=generate_id("sessres", self._session_id, scope=PlatformScope.ORGANIZATION),
            session_id=self._session_id,
            organization_id=self._org_id,
            started_at=self._started_at,
            finished_at=self._finished_at,
            snapshot_refs=tuple(self._snapshot_refs),
            patterns_detected=self._patterns_detected,
            trends_computed=self._trends_computed,
            outcomes_tracked=self._outcomes_tracked,
            version=vers, provenance=prov,
        )

    def diagnostics(self) -> LearningSessionDiagnostics:
        return LearningSessionDiagnostics(
            organization_id=self._org_id, session_id=self._session_id,
        )

    def metrics(self) -> LearningSessionMetrics:
        return LearningSessionMetrics(
            snapshots_captured=len(self._snapshot_refs),
            patterns_detected=self._patterns_detected,
            trends_computed=self._trends_computed,
            outcomes_tracked=self._outcomes_tracked,
        )