"""Job orchestration contracts — MRP-10 / P10-S2 (ADR-013)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class JobType(str, Enum):
    WORKSPACE_BUILD = "workspace.build"
    FLEET_SCAN = "fleet.scan"
    FLEET_ANALYZE = "fleet.analyze"


@dataclass(frozen=True)
class JobRecord:
    job_id: str
    job_type: str
    status: JobStatus
    created_at: str
    project_root: str
    result: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "job_type": self.job_type,
            "status": self.status.value,
            "created_at": self.created_at,
            "project_root": self.project_root,
            "result": self.result,
            "error": self.error,
        }


@dataclass(frozen=True)
class FleetScanJob:
    """Request to scan multiple repos via the job queue (Organization+ profile)."""

    org_id: str
    repo_roots: tuple[str, ...]
    persist: bool = False
    scan_mode: str = "quick"
    parallel_workers: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "repo_roots": list(self.repo_roots),
            "persist": self.persist,
            "scan_mode": self.scan_mode,
            "parallel_workers": self.parallel_workers,
        }


@dataclass(frozen=True)
class FleetAnalyzeJob:
    """Re-analyze persisted scans across a fleet without re-scanning (P6-3)."""

    org_id: str
    repo_roots: tuple[str, ...]
    scan_id: str | None = None
    persist: bool = False
    parallel_workers: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "repo_roots": list(self.repo_roots),
            "scan_id": self.scan_id,
            "persist": self.persist,
            "parallel_workers": self.parallel_workers,
        }


@dataclass(frozen=True)
class JobPollResult:
    job: JobRecord
    completed: int = 0
    failed: int = 0
    repo_results: tuple[dict[str, Any], ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        payload = self.job.to_dict()
        payload.update(
            {
                "completed": self.completed,
                "failed": self.failed,
                "repo_results": list(self.repo_results),
            }
        )
        return payload


class JobQueue(Protocol):
    """Public job queue seam for fleet and workspace async work."""

    def submit_workspace_build(self, project_root: str, *, persist: bool = False) -> JobRecord: ...

    def submit_fleet_scan(self, job: FleetScanJob) -> JobRecord: ...

    def submit_fleet_analyze(self, job: FleetAnalyzeJob) -> JobRecord: ...

    def get(self, job_id: str) -> JobRecord | None: ...
