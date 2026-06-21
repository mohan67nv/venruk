"""Job orchestration seam — MRP-09 / IF IS8, MRP-10 / P10-S2 fleet contract."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from venruk.app.job_contracts import (
    FleetScanJob,
    JobPollResult,
    JobRecord,
    JobStatus,
)


class JobOrchestrator:
    """In-process job queue implementing ``JobQueue`` (worker external in Phase 6)."""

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
        created_at = datetime.now(UTC).isoformat()
        with self._lock:
            self._jobs[job_id] = JobRecord(
                job_id=job_id,
                job_type="workspace.build",
                status=JobStatus.QUEUED,
                created_at=created_at,
                project_root=root,
            )

        try:
            from venruk.app.workspace_service import WorkspaceService

            workspace = WorkspaceService().build(root, persist=persist, notify_runtime=False)
            finished = JobRecord(
                job_id=job_id,
                job_type="workspace.build",
                status=JobStatus.SUCCEEDED,
                created_at=created_at,
                project_root=root,
                result={"workspace_id": workspace.workspace_id},
            )
        except Exception as exc:
            finished = JobRecord(
                job_id=job_id,
                job_type="workspace.build",
                status=JobStatus.FAILED,
                created_at=created_at,
                project_root=root,
                error=str(exc)[:500],
            )

        with self._lock:
            self._jobs[job_id] = finished
        return finished

    def submit_fleet_scan(self, job: FleetScanJob) -> JobRecord:
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        created_at = datetime.now(UTC).isoformat()
        with self._lock:
            self._jobs[job_id] = JobRecord(
                job_id=job_id,
                job_type="fleet.scan",
                status=JobStatus.RUNNING,
                created_at=created_at,
                project_root=job.org_id,
            )

        repo_results: list[dict[str, object]] = []
        completed = 0
        failed = 0
        for repo_root in job.repo_roots:
            try:
                from venruk.app.scan_service import ScanService
                from venruk.core.models import ScanMode

                mode = ScanMode.QUICK if job.scan_mode == "quick" else ScanMode.FULL
                scan = ScanService(root_path=Path(repo_root)).scan(
                    scan_mode=mode,
                    persist=job.persist,
                )
                completed += 1
                repo_results.append(
                    {
                        "repo_root": repo_root,
                        "status": "succeeded",
                        "scan_id": scan.scan_id,
                        "finding_count": len(scan.findings),
                    }
                )
            except Exception as exc:
                failed += 1
                repo_results.append(
                    {
                        "repo_root": repo_root,
                        "status": "failed",
                        "error": str(exc)[:200],
                    }
                )

        status = JobStatus.SUCCEEDED if failed == 0 else JobStatus.FAILED
        finished = JobRecord(
            job_id=job_id,
            job_type="fleet.scan",
            status=status,
            created_at=created_at,
            project_root=job.org_id,
            result={
                "org_id": job.org_id,
                "completed": completed,
                "failed": failed,
                "repo_results": repo_results,
            },
        )
        with self._lock:
            self._jobs[job_id] = finished
        return finished

    def poll(self, job_id: str) -> JobPollResult | None:
        record = self.get(job_id)
        if record is None:
            return None
        result = record.result or {}
        return JobPollResult(
            job=record,
            completed=int(result.get("completed", 0)),
            failed=int(result.get("failed", 0)),
            repo_results=tuple(result.get("repo_results", [])),
        )

    def get(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)


_default_orchestrator: JobOrchestrator | None = None


def get_job_orchestrator() -> JobOrchestrator:
    global _default_orchestrator
    if _default_orchestrator is None:
        _default_orchestrator = JobOrchestrator()
    return _default_orchestrator
