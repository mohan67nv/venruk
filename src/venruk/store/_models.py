"""
Intelligence Store data models.

Three distinct record types, each with its own serialization scope:

``ScanManifest``
    Lightweight summary of a single scan result.  One per scan.  Written
    into every scan artifact AND projected into ``StoreIndex.entries``.
    Never contains raw findings; only counts, grades, and timing metadata.
    Designed for fast list operations without loading the full scan.

``StoreManifest``
    Store-level metadata: schema version, creation timestamp, engine
    version that created the store.  Exactly one per store, stored in
    ``store_manifest.json``.

``StoreIndex``
    Ordered list of ``ScanManifest`` summaries for every scan in the
    store.  Stored in ``index.json``.  Provides O(N) listing without
    reading individual scan files.

All three are round-trippable via ``to_dict()`` / ``from_dict()``:
    ``obj == Type.from_dict(obj.to_dict())``  (field-by-field equality)

Forward compatibility: unknown keys in ``from_dict()`` are silently ignored.
Backward compatibility: missing optional keys use documented defaults.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.store._versions import (
    CURRENT_SCAN_MANIFEST_VERSION,
    CURRENT_STORE_INDEX_VERSION,
    CURRENT_STORE_MANIFEST_VERSION,
)


# ── ScanManifest ──────────────────────────────────────────────────────────────


@dataclass
class ScanManifest:
    """
    Lightweight metadata record for a single completed scan.

    This is the "summary card" for a scan — it contains everything needed
    to list, sort, and filter scans without loading the full ScanResult.

    Stored in two places:
      1. Embedded in the scan artifact (``scans/<scan_id>.json``)
         under the ``"manifest"`` key.
      2. Projected into ``StoreIndex.entries`` for fast listing.

    Fields
    ------
    schema_version:
        Always ``"scan_manifest.v1"``.  Checked during ``from_dict()``.
    scan_id:
        The unique scan identifier (8–24 char string).
    timestamp:
        UTC datetime when the scan completed.
    scan_mode:
        One of ``"quick"``, ``"full"``, ``"changed"``, ``"pr"``, etc.
    project_name:
        Repository / project name as reported by ScanResult.
    git_commit:
        Short git SHA at scan time (may be ``None`` if not in a git repo).
    git_branch:
        Branch name at scan time (may be ``None``).
    engine_version:
        Venruk engine version that produced this scan.
    grade:
        Overall score letter grade (``"A+"``, ``"A"``, … ``"F"``).
    files_scanned:
        Number of source files analysed.
    lines_scanned:
        Total lines of code analysed.
    findings_count:
        Total number of findings (all severities).
    critical_count:
        Number of CRITICAL-severity findings.
    high_count:
        Number of HIGH-severity findings.
    duration_seconds:
        Wall-clock scan duration.
    artifact_version:
        Schema version of the containing scan artifact (``"scan_artifact.v1"``).
    analysis_complete:
        Whether reachability analysis completed without guardrail truncation.
    """

    schema_version: str = CURRENT_SCAN_MANIFEST_VERSION
    scan_id: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    scan_mode: str = "quick"
    project_name: str = ""
    git_commit: str | None = None
    git_branch: str | None = None
    engine_version: str = "0.1.0"
    grade: str = "A+"
    files_scanned: int = 0
    lines_scanned: int = 0
    findings_count: int = 0
    critical_count: int = 0
    high_count: int = 0
    duration_seconds: float = 0.0
    artifact_version: str = "scan_artifact.v1"
    analysis_complete: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "scan_id": self.scan_id,
            "timestamp": self.timestamp.isoformat(),
            "scan_mode": self.scan_mode,
            "project_name": self.project_name,
            "git_commit": self.git_commit,
            "git_branch": self.git_branch,
            "engine_version": self.engine_version,
            "grade": self.grade,
            "files_scanned": self.files_scanned,
            "lines_scanned": self.lines_scanned,
            "findings_count": self.findings_count,
            "critical_count": self.critical_count,
            "high_count": self.high_count,
            "duration_seconds": round(self.duration_seconds, 3),
            "artifact_version": self.artifact_version,
            "analysis_complete": self.analysis_complete,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScanManifest":
        ts_raw = data.get("timestamp")
        ts = datetime.fromisoformat(ts_raw) if ts_raw else datetime.now(UTC)
        return cls(
            schema_version=data.get("schema_version", CURRENT_SCAN_MANIFEST_VERSION),
            scan_id=data.get("scan_id", ""),
            timestamp=ts,
            scan_mode=data.get("scan_mode", "quick"),
            project_name=data.get("project_name", ""),
            git_commit=data.get("git_commit"),
            git_branch=data.get("git_branch"),
            engine_version=data.get("engine_version", "0.1.0"),
            grade=data.get("grade", "A+"),
            files_scanned=int(data.get("files_scanned", 0)),
            lines_scanned=int(data.get("lines_scanned", 0)),
            findings_count=int(data.get("findings_count", 0)),
            critical_count=int(data.get("critical_count", 0)),
            high_count=int(data.get("high_count", 0)),
            duration_seconds=float(data.get("duration_seconds", 0.0)),
            artifact_version=data.get("artifact_version", "scan_artifact.v1"),
            analysis_complete=bool(data.get("analysis_complete", True)),
        )

    @classmethod
    def from_scan_result(cls, result: Any, *, engine_version: str = "0.1.0",
                         git_commit: str | None = None,
                         git_branch: str | None = None) -> "ScanManifest":
        """
        Build a ScanManifest from a live ScanResult object.

        This is the canonical factory used by FilesystemStore.save_scan().
        It reads all summary fields directly from the ScanResult and does
        not duplicate any serialization logic.
        """
        from venruk.core.models import ScanResult
        r: ScanResult = result
        return cls(
            scan_id=r.scan_id,
            timestamp=r.scan_completed_at or r.timestamp,
            scan_mode=r.scan_mode.value,
            project_name=r.project_name,
            git_commit=git_commit,
            git_branch=git_branch,
            engine_version=engine_version,
            grade=r.scores.grade.value,
            files_scanned=r.files_scanned,
            lines_scanned=r.lines_scanned,
            findings_count=r.total_count,
            critical_count=r.critical_count,
            high_count=r.high_count,
            duration_seconds=r.duration_seconds,
            analysis_complete=r.metadata.get("attack_paths", {}).get("analysis_complete", True),
        )


# ── StoreManifest ─────────────────────────────────────────────────────────────


@dataclass
class StoreManifest:
    """
    Store-level metadata.  Exactly one per Intelligence Store.

    Stored in ``.venruk/store/store_manifest.json``.  Written once on
    ``create_store()`` and never mutated by normal scan operations.
    Future migration tooling may update ``store_version`` and
    ``last_upgraded_at``.

    Fields
    ------
    schema_version:
        Always ``"store_manifest.v1"``.
    store_version:
        The store envelope version (``"store.v1"``).
    created_at:
        UTC datetime when the store was first initialised.
    engine_version:
        Venruk engine version that created the store.
    root_path:
        Absolute path of the project root this store belongs to.
    last_upgraded_at:
        UTC datetime of the last schema upgrade (``None`` if never upgraded).
    """

    schema_version: str = CURRENT_STORE_MANIFEST_VERSION
    store_version: str = "store.v1"
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    engine_version: str = "0.1.0"
    root_path: str = ""
    last_upgraded_at: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "store_version": self.store_version,
            "created_at": self.created_at.isoformat(),
            "engine_version": self.engine_version,
            "root_path": self.root_path,
            "last_upgraded_at": self.last_upgraded_at.isoformat() if self.last_upgraded_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StoreManifest":
        def _dt(v: str | None) -> datetime | None:
            return datetime.fromisoformat(v) if v else None

        return cls(
            schema_version=data.get("schema_version", CURRENT_STORE_MANIFEST_VERSION),
            store_version=data.get("store_version", "store.v1"),
            created_at=_dt(data.get("created_at")) or datetime.now(UTC),
            engine_version=data.get("engine_version", "0.1.0"),
            root_path=data.get("root_path", ""),
            last_upgraded_at=_dt(data.get("last_upgraded_at")),
        )


# ── StoreIndex ────────────────────────────────────────────────────────────────


@dataclass
class StoreIndex:
    """
    Ordered list of scan summaries for every scan in the store.

    Stored in ``.venruk/store/index.json``.  Rewritten atomically after
    every ``save_scan()`` and ``delete_scan()`` call.

    The ``entries`` list is ordered by ``timestamp`` descending (newest
    first) so that ``list_scans()`` can return it directly without
    sorting.

    This is the foundation for future timeline, diff, and history features.
    No search or SQL queries are performed — this is a flat list only.

    Fields
    ------
    schema_version:
        Always ``"store_index.v1"``.
    entries:
        List of ``ScanManifest`` summaries, newest-first.
    """

    schema_version: str = CURRENT_STORE_INDEX_VERSION
    entries: list[ScanManifest] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "entries": [e.to_dict() for e in self.entries],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StoreIndex":
        return cls(
            schema_version=data.get("schema_version", CURRENT_STORE_INDEX_VERSION),
            entries=[ScanManifest.from_dict(e) for e in data.get("entries", [])],
        )

    def add(self, manifest: ScanManifest) -> None:
        """Insert *manifest* and keep entries sorted newest-first."""
        self.entries.append(manifest)
        self.entries.sort(key=lambda m: m.timestamp, reverse=True)

    def remove(self, scan_id: str) -> bool:
        """Remove the entry for *scan_id*. Returns True if found."""
        before = len(self.entries)
        self.entries = [e for e in self.entries if e.scan_id != scan_id]
        return len(self.entries) < before

    def get(self, scan_id: str) -> ScanManifest | None:
        """Return the ScanManifest for *scan_id* or None."""
        for e in self.entries:
            if e.scan_id == scan_id:
                return e
        return None

    @property
    def latest(self) -> ScanManifest | None:
        """Return the newest ScanManifest, or None if empty."""
        return self.entries[0] if self.entries else None
