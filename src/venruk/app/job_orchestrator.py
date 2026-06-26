"""Job orchestration seam — MRP-09 / IF IS8, MRP-10 / P10-S2, P6-3 fleet batch."""
from __future__ import annotations

import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from venruk.app.job_contracts import (
    FleetAnalyzeJob,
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

    def _resolve_parallel_workers(
        self,
        repo_roots: tuple[str, ...],
        override: int | None,
    ) -> int:
        if override is not None and override > 0:
            return override
        if repo_roots:
            try:
                from venruk.core.config import load_config

                cfg = load_config(Path(repo_roots[0]))
                return max(1, int(cfg.fleet.parallel_workers))
            except Exception:
                pass
        return 8

    def _run_fleet_batch(
        self,
        repo_roots: tuple[str, ...],
        worker_fn: Callable[[str], dict[str, object]],
        *,
        parallel_workers: int | None = None,
    ) -> tuple[list[dict[str, object]], int, int, str, int]:
        workers = self._resolve_parallel_workers(repo_roots, parallel_workers)
        if workers <= 1 or len(repo_roots) <= 1:
            repo_results: list[dict[str, object]] = []
            completed = 0
            failed = 0
            for repo_root in repo_roots:
                result = worker_fn(repo_root)
                repo_results.append(result)
                if result.get("status") == "succeeded":
                    completed += 1
                else:
                    failed += 1
            return repo_results, completed, failed, "sequential", workers

        ordered: dict[str, dict[str, object]] = {}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(worker_fn, root): root for root in repo_roots}
            for fut in as_completed(futures):
                root = futures[fut]
                try:
                    ordered[root] = fut.result()
                except Exception as exc:
                    ordered[root] = {
                        "repo_root": root,
                        "status": "failed",
                        "error": str(exc)[:200],
                    }

        repo_results = [ordered[root] for root in repo_roots]
        completed = sum(1 for item in repo_results if item.get("status") == "succeeded")
        failed = len(repo_results) - completed
        return repo_results, completed, failed, "parallel", workers

    def _scan_repo(self, repo_root: str, job: FleetScanJob) -> dict[str, object]:
        try:
            from venruk.app.scan_service import ScanService
            from venruk.core.models import ScanMode

            mode = ScanMode.QUICK if job.scan_mode == "quick" else ScanMode.FULL
            scan = ScanService(root_path=Path(repo_root)).scan(
                scan_mode=mode,
                persist=job.persist,
            )
            return {
                "repo_root": repo_root,
                "status": "succeeded",
                "scan_id": scan.scan_id,
                "finding_count": len(scan.findings),
            }
        except Exception as exc:
            return {
                "repo_root": repo_root,
                "status": "failed",
                "error": str(exc)[:200],
            }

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

        repo_results, completed, failed, batch_mode, workers = self._run_fleet_batch(
            job.repo_roots,
            lambda root: self._scan_repo(root, job),
            parallel_workers=job.parallel_workers,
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
                "batch_mode": batch_mode,
                "parallel_workers": workers,
                "repo_results": repo_results,
            },
        )
        with self._lock:
            self._jobs[job_id] = finished
        return finished

    def _analyze_repo(self, repo_root: str, job: FleetAnalyzeJob) -> dict[str, object]:
        try:
            from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
            from venruk.core.config import load_config

            config = load_config(Path(repo_root))
            orchestrator = IntelligenceRuntimeOrchestrator(
                Path(repo_root),
                config=config,
            )
            result = orchestrator.analyze_incremental(
                scan_id=job.scan_id,
                persist=job.persist,
            )
            if result.errors:
                return {
                    "repo_root": repo_root,
                    "status": "failed",
                    "error": "; ".join(result.errors)[:200],
                }
            return {
                "repo_root": repo_root,
                "status": "succeeded",
                "scan_id": result.scan_id,
                "analyze_ok": result.ok,
            }
        except Exception as exc:
            return {
                "repo_root": repo_root,
                "status": "failed",
                "error": str(exc)[:200],
            }

    def submit_fleet_analyze(self, job: FleetAnalyzeJob) -> JobRecord:
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        created_at = datetime.now(UTC).isoformat()
        with self._lock:
            self._jobs[job_id] = JobRecord(
                job_id=job_id,
                job_type="fleet.analyze",
                status=JobStatus.RUNNING,
                created_at=created_at,
                project_root=job.org_id,
            )

        repo_results, completed, failed, batch_mode, workers = self._run_fleet_batch(
            job.repo_roots,
            lambda root: self._analyze_repo(root, job),
            parallel_workers=job.parallel_workers,
        )

        status = JobStatus.SUCCEEDED if failed == 0 else JobStatus.FAILED
        finished = JobRecord(
            job_id=job_id,
            job_type="fleet.analyze",
            status=status,
            created_at=created_at,
            project_root=job.org_id,
            result={
                "org_id": job.org_id,
                "completed": completed,
                "failed": failed,
                "batch_mode": batch_mode,
                "parallel_workers": workers,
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
