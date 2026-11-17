"""Job orchestration seam — MRP-09/10, P6-3 fleet batch, P6-4 worker queue."""

from __future__ import annotations

import threading
import uuid
from datetime import UTC, datetime
from threading import Lock
from typing import Any

from venruk.app.job_contracts import (
    FleetAnalyzeJob,
    FleetScanJob,
    FleetSnapshotJob,
    JobPollResult,
    JobRecord,
    JobStatus,
    LearningSnapshotJob,
)
from venruk.app.job_executor import JobExecutor
from venruk.platform.queue_backend import (
    QueueBackend,
    QueueEnvelope,
    resolve_queue_backend,
    resolve_worker_mode,
)
from venruk.trust.tenant import TenantContext, TenantIsolationGuard


class JobOrchestrator:
    """Job queue with pluggable backend and tenant-scoped execution."""

    def __init__(
        self,
        *,
        queue: QueueBackend | None = None,
        worker_mode: str | None = None,
    ) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._lock = Lock()
        self._queue = queue or resolve_queue_backend()
        self._worker_mode = (worker_mode or resolve_worker_mode()).lower()
        self._isolation = TenantIsolationGuard()

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

    def _new_job_id(self) -> str:
        return f"job-{uuid.uuid4().hex[:12]}"

    def _store(self, record: JobRecord) -> JobRecord:
        with self._lock:
            self._jobs[record.job_id] = record
        return record

    def _enqueue(
        self,
        *,
        job_type: str,
        tenant_id: str,
        project_root: str,
        payload: dict[str, Any],
    ) -> JobRecord:
        job_id = self._new_job_id()
        created_at = self._now()
        queued = JobRecord(
            job_id=job_id,
            job_type=job_type,
            status=JobStatus.QUEUED,
            created_at=created_at,
            project_root=project_root,
            tenant_id=tenant_id,
        )
        self._store(queued)
        self._queue.enqueue(
            QueueEnvelope(
                job_id=job_id,
                tenant_id=tenant_id,
                job_type=job_type,
                payload=payload,
            )
        )
        if self._worker_mode == "inline":
            return self.process_envelope(
                QueueEnvelope(
                    job_id=job_id, tenant_id=tenant_id, job_type=job_type, payload=payload
                )
            )
        if self._worker_mode == "async":
            thread = threading.Thread(
                target=self.process_envelope,
                args=(
                    QueueEnvelope(
                        job_id=job_id,
                        tenant_id=tenant_id,
                        job_type=job_type,
                        payload=payload,
                    ),
                ),
                daemon=True,
            )
            thread.start()
        return queued

    def process_envelope(self, envelope: QueueEnvelope) -> JobRecord:
        existing = self.get(envelope.job_id)
        created_at = existing.created_at if existing else self._now()
        project_root = (
            existing.project_root if existing else envelope.payload.get("project_root", ".")
        )
        running = JobRecord(
            job_id=envelope.job_id,
            job_type=envelope.job_type,
            status=JobStatus.RUNNING,
            created_at=created_at,
            project_root=str(project_root),
            tenant_id=envelope.tenant_id,
        )
        self._store(running)

        tenant_ctx = TenantContext(tenant_id=envelope.tenant_id)
        executor = JobExecutor(tenant=tenant_ctx)
        payload = dict(envelope.payload)
        if "repo_roots" in payload:
            payload["repo_roots"] = tuple(payload["repo_roots"])

        try:
            if envelope.job_type == "workspace.build":
                result = executor.execute_workspace_build(
                    str(payload["project_root"]),
                    persist=bool(payload.get("persist", False)),
                )
            elif envelope.job_type == "fleet.scan":
                job = FleetScanJob(**payload)
                result = executor.execute_fleet_scan(job)
            elif envelope.job_type == "fleet.analyze":
                job = FleetAnalyzeJob(**payload)
                result = executor.execute_fleet_analyze(job)
            elif envelope.job_type == "learning.snapshot":
                job = LearningSnapshotJob(**payload)
                result = executor.execute_learning_snapshot(job)
            elif envelope.job_type == "fleet.snapshot":
                job = FleetSnapshotJob(**payload)
                result = executor.execute_fleet_snapshot(job)
            else:
                raise ValueError(f"Unknown job type: {envelope.job_type}")

            failed = int(result.get("failed", 0)) if isinstance(result.get("failed"), int) else 0
            status = JobStatus.SUCCEEDED if failed == 0 else JobStatus.FAILED
            finished = JobRecord(
                job_id=envelope.job_id,
                job_type=envelope.job_type,
                status=status,
                created_at=created_at,
                project_root=str(project_root),
                tenant_id=envelope.tenant_id,
                result=result,
            )
            self._queue.ack(envelope.job_id)
        except Exception as exc:
            finished = JobRecord(
                job_id=envelope.job_id,
                job_type=envelope.job_type,
                status=JobStatus.FAILED,
                created_at=created_at,
                project_root=str(project_root),
                tenant_id=envelope.tenant_id,
                error=str(exc)[:500],
            )
            self._queue.nack(envelope.job_id, str(exc))

        self._record_billing(finished)
        return self._store(finished)

    def _record_billing(self, record: JobRecord) -> None:
        try:
            import os

            from venruk.platform.billing import meter_from_job_result, resolve_billing_meter
            from venruk.platform.tier_gate import MeteredEntitlementGuard, TenantConfig, Tier

            tier_name = str(
                (record.result or {}).get("billing_tier")
                or os.environ.get("VENRUK_BILLING_TIER", "free")
            ).lower()
            try:
                tier = Tier(tier_name)
            except ValueError:
                tier = Tier.FREE
            tenant = TenantConfig(tier=tier, tenant_id=record.tenant_id)
            guard = MeteredEntitlementGuard()
            if not guard.can_record_metered_job(tenant, record.job_type):
                return

            event = meter_from_job_result(
                tenant_id=record.tenant_id,
                job_type=record.job_type,
                job_id=record.job_id,
                status=record.status.value,
                result=record.result or None,
            )
            resolve_billing_meter().record_job(event)
        except Exception:
            pass

    def run_worker_once(self, *, timeout: float = 1.0) -> JobRecord | None:
        envelope = self._queue.dequeue(timeout=timeout)
        if envelope is None:
            return None
        return self.process_envelope(envelope)

    def submit_workspace_build(
        self,
        project_root: str,
        *,
        tenant_id: str = "default",
        persist: bool = False,
    ) -> JobRecord:
        root = str(project_root)
        return self._enqueue(
            job_type="workspace.build",
            tenant_id=tenant_id,
            project_root=root,
            payload={"project_root": root, "persist": persist},
        )

    def submit_fleet_scan(self, job: FleetScanJob) -> JobRecord:
        return self._enqueue(
            job_type="fleet.scan",
            tenant_id=job.tenant_id,
            project_root=job.org_id,
            payload=job.to_dict(),
        )

    def submit_fleet_analyze(self, job: FleetAnalyzeJob) -> JobRecord:
        return self._enqueue(
            job_type="fleet.analyze",
            tenant_id=job.tenant_id,
            project_root=job.org_id,
            payload=job.to_dict(),
        )

    def submit_learning_snapshot(self, job: LearningSnapshotJob) -> JobRecord:
        return self._enqueue(
            job_type="learning.snapshot",
            tenant_id=job.tenant_id,
            project_root=job.project_root,
            payload=job.to_dict(),
        )

    def submit_fleet_snapshot(self, job: FleetSnapshotJob) -> JobRecord:
        return self._enqueue(
            job_type="fleet.snapshot",
            tenant_id=job.tenant_id,
            project_root=job.project_root,
            payload=job.to_dict(),
        )

    def poll(self, job_id: str, *, tenant_id: str | None = None) -> JobPollResult | None:
        record = self.get(job_id, tenant_id=tenant_id)
        if record is None:
            return None
        result = record.result or {}
        return JobPollResult(
            job=record,
            completed=int(result.get("completed", 0)),
            failed=int(result.get("failed", 0)),
            repo_results=tuple(result.get("repo_results", [])),
        )

    def get(self, job_id: str, *, tenant_id: str | None = None) -> JobRecord | None:
        with self._lock:
            record = self._jobs.get(job_id)
        if record is None:
            return None
        if tenant_id is not None:
            self._isolation.check(tenant_id, record.tenant_id)
        return record

    def worker_status(self) -> dict[str, Any]:
        stats = self._queue.retry_stats()
        return {
            "worker_mode": self._worker_mode,
            "queue_depth": stats.get("queue_depth"),
            "pending": stats.get("pending"),
            "dlq_count": stats.get("dlq_count", 0),
            "in_flight_attempts": stats.get("in_flight_attempts", {}),
        }

    def dead_letters(self) -> list[dict[str, Any]]:
        return [record.to_dict() for record in self._queue.list_dead_letters()]


_default_orchestrator: JobOrchestrator | None = None


def get_job_orchestrator() -> JobOrchestrator:
    global _default_orchestrator
    if _default_orchestrator is None:
        _default_orchestrator = JobOrchestrator()
    return _default_orchestrator


def reset_job_orchestrator(
    *,
    queue: QueueBackend | None = None,
    worker_mode: str | None = None,
) -> JobOrchestrator:
    """Test helper — replace the process-wide orchestrator."""
    global _default_orchestrator
    _default_orchestrator = JobOrchestrator(queue=queue, worker_mode=worker_mode)
    return _default_orchestrator
