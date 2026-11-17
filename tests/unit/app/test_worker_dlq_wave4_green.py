"""P-06 Wave 4 — worker retry + DLQ visibility (H-17)."""
from __future__ import annotations

import pytest

from venruk.app.job_contracts import JobRecord, JobStatus
from venruk.app.job_orchestrator import JobOrchestrator, reset_job_orchestrator
from venruk.platform.queue_backend import MAX_JOB_ATTEMPTS, InMemoryQueueBackend, QueueEnvelope


@pytest.fixture(autouse=True)
def _reset_orchestrator() -> None:
    reset_job_orchestrator(queue=InMemoryQueueBackend(), worker_mode="consumer")
    yield
    reset_job_orchestrator()


def _enqueue_unknown_job(orchestrator: JobOrchestrator, queue: InMemoryQueueBackend) -> None:
    envelope = QueueEnvelope(
        job_id="job-dlq-test",
        tenant_id="tenant-a",
        job_type="unknown.type",
        payload={"project_root": "/tmp/project"},
    )
    orchestrator._store(
        JobRecord(
            job_id=envelope.job_id,
            job_type=envelope.job_type,
            status=JobStatus.QUEUED,
            created_at=orchestrator._now(),
            project_root="/tmp/project",
            tenant_id=envelope.tenant_id,
        )
    )
    queue.enqueue(envelope)


def test_failed_job_moves_to_dlq_after_max_attempts() -> None:
    queue = InMemoryQueueBackend()
    orchestrator = JobOrchestrator(queue=queue, worker_mode="consumer")
    _enqueue_unknown_job(orchestrator, queue)

    for _ in range(MAX_JOB_ATTEMPTS):
        orchestrator.run_worker_once(timeout=0.01)

    dead_letters = orchestrator.dead_letters()
    assert len(dead_letters) == 1
    assert dead_letters[0]["job_type"] == "unknown.type"
    assert dead_letters[0]["attempts"] == MAX_JOB_ATTEMPTS
    assert "Unknown job type" in dead_letters[0]["error"]

    status = orchestrator.worker_status()
    assert status["dlq_count"] == 1


def test_successful_job_does_not_land_in_dlq() -> None:
    queue = InMemoryQueueBackend()
    orchestrator = JobOrchestrator(queue=queue, worker_mode="consumer")
    envelope = QueueEnvelope(
        job_id="job-ok",
        tenant_id="tenant-a",
        job_type="workspace.build",
        payload={"project_root": "/tmp/project", "persist": False},
    )
    orchestrator._store(
        JobRecord(
            job_id=envelope.job_id,
            job_type=envelope.job_type,
            status=JobStatus.QUEUED,
            created_at=orchestrator._now(),
            project_root="/tmp/project",
            tenant_id=envelope.tenant_id,
        )
    )
    queue.enqueue(envelope)

    from unittest.mock import patch

    from venruk.app.job_executor import JobExecutor

    with patch.object(
        JobExecutor,
        "execute_workspace_build",
        return_value={"completed": 1, "failed": 0},
    ):
        finished = orchestrator.run_worker_once(timeout=0.01)

    assert finished is not None
    assert finished.status == JobStatus.SUCCEEDED
    assert orchestrator.dead_letters() == []
    assert orchestrator.worker_status()["dlq_count"] == 0
