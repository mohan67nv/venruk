"""Job orchestration seam — MRP-09 / IF IS8 (stub; worker in MRP-10+)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from threading import Lock
from typing import Any


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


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


class JobOrchestrator:
    """In-process job queue stub for async workspace builds (ADR-013)."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._lock = Lock()

    def submit_workspace_build(
        self,
        project_root: Path | str,
        *,
        persist: bool = False,
    ) -> JobRecord:
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        root = str(Path(project_root).resolve())
        record = JobRecord(
            job_id=job_id,
            job_type="workspace.build",
            status=JobStatus.QUEUED,
            created_at=datetime.now(UTC).isoformat(),
            project_root=root,
        )
        with self._lock:
            self._jobs[job_id] = record

        try:
            from venruk.app.workspace_service import WorkspaceService

            workspace = WorkspaceService().build(root, persist=persist, notify_runtime=False)
            finished = JobRecord(
                job_id=job_id,
                job_type=record.job_type,
                status=JobStatus.SUCCEEDED,
                created_at=record.created_at,
                project_root=root,
                result={"workspace_id": workspace.workspace_id},
            )
        except Exception as exc:
            finished = JobRecord(
                job_id=job_id,
                job_type=record.job_type,
                status=JobStatus.FAILED,
                created_at=record.created_at,
                project_root=root,
                error=str(exc)[:500],
            )

        with self._lock:
            self._jobs[job_id] = finished
        return finished

    def get(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)


_default_orchestrator: JobOrchestrator | None = None


def get_job_orchestrator() -> JobOrchestrator:
    global _default_orchestrator
    if _default_orchestrator is None:
        _default_orchestrator = JobOrchestrator()
    return _default_orchestrator
