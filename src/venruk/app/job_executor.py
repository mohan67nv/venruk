"""P6-4 — job execution handlers (scan, analyze, snapshot)."""
from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from venruk.app.job_contracts import (
    FleetAnalyzeJob,
    FleetScanJob,
    FleetSnapshotJob,
    LearningSnapshotJob,
)
from venruk.trust.tenant import TenantContext


class JobExecutor:
    """Runs queued intelligence jobs under an optional tenant context."""

    def __init__(self, tenant: TenantContext | None = None) -> None:
        self._tenant = tenant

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

    def execute_workspace_build(
        self,
        project_root: str,
        *,
        persist: bool = False,
    ) -> dict[str, object]:
        from venruk.app.workspace_service import WorkspaceService

        workspace = WorkspaceService().build(project_root, persist=persist, notify_runtime=False)
        return {"workspace_id": workspace.workspace_id}

    def execute_fleet_scan(self, job: FleetScanJob) -> dict[str, object]:
        def _scan_repo(repo_root: str) -> dict[str, object]:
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

        repo_results, completed, failed, batch_mode, workers = self._run_fleet_batch(
            job.repo_roots,
            _scan_repo,
            parallel_workers=job.parallel_workers,
        )
        return {
            "org_id": job.org_id,
            "tenant_id": job.tenant_id,
            "completed": completed,
            "failed": failed,
            "batch_mode": batch_mode,
            "parallel_workers": workers,
            "repo_results": repo_results,
        }

    def execute_fleet_analyze(self, job: FleetAnalyzeJob) -> dict[str, object]:
        def _analyze_repo(repo_root: str) -> dict[str, object]:
            try:
                from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
                from venruk.core.config import load_config

                config = load_config(Path(repo_root))
                orchestrator = IntelligenceRuntimeOrchestrator(Path(repo_root), config=config)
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

        repo_results, completed, failed, batch_mode, workers = self._run_fleet_batch(
            job.repo_roots,
            _analyze_repo,
            parallel_workers=job.parallel_workers,
        )
        return {
            "org_id": job.org_id,
            "tenant_id": job.tenant_id,
            "completed": completed,
            "failed": failed,
            "batch_mode": batch_mode,
            "parallel_workers": workers,
            "repo_results": repo_results,
        }

    def execute_learning_snapshot(self, job: LearningSnapshotJob) -> dict[str, object]:
        from venruk.fleet.persistence import default_registry_path, load_fleet_registry
        from venruk.learning.fabric import LearningFabric

        root = Path(job.project_root).resolve()
        registry_path = (
            Path(job.fleet_registry_path)
            if job.fleet_registry_path
            else default_registry_path(root)
        )
        if not registry_path.exists():
            raise FileNotFoundError(f"Fleet registry not found: {registry_path}")

        fabric = load_fleet_registry(registry_path)
        learning = LearningFabric()
        ref = learning.snapshot_now(fabric, organization_id=job.organization_id)
        return {
            "tenant_id": job.tenant_id,
            "organization_id": job.organization_id,
            "snapshot_ref": str(ref),
            "fleet_registry_path": str(registry_path),
        }

    def execute_fleet_snapshot(self, job: FleetSnapshotJob) -> dict[str, object]:
        """Enterprise hourly fleet snapshot — optional analyze then Gen3 snapshot."""
        analyze_result: dict[str, object] | None = None
        if job.repo_roots:
            analyze_job = FleetAnalyzeJob(
                tenant_id=job.tenant_id,
                org_id=job.org_id,
                repo_roots=job.repo_roots,
                parallel_workers=job.parallel_workers,
            )
            analyze_result = self.execute_fleet_analyze(analyze_job)

        snapshot_job = LearningSnapshotJob(
            tenant_id=job.tenant_id,
            organization_id=job.org_id,
            project_root=job.project_root,
            fleet_registry_path=job.fleet_registry_path,
        )
        snapshot_result = self.execute_learning_snapshot(snapshot_job)
        payload = {
            "tenant_id": job.tenant_id,
            "org_id": job.org_id,
            "cron": job.cron,
            **snapshot_result,
        }
        if analyze_result is not None:
            payload["analyze"] = analyze_result
            payload["failed"] = int(analyze_result.get("failed", 0))
        return payload
