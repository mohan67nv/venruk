"""FND5 — weekly engineering brief scheduler stub."""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ScheduledBriefConfig:
    tenant_id: str
    cron_expr: str = "0 8 * * 1"
    enabled: bool = True


@dataclass(frozen=True)
class EngineeringBriefJob:
    job_id: str
    tenant_id: str
    scheduled_at: str
    status: str
    brief_snapshot_id: str | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "tenant_id": self.tenant_id,
            "scheduled_at": self.scheduled_at,
            "status": self.status,
            "brief_snapshot_id": self.brief_snapshot_id,
            "error": self.error,
        }


class WeeklyBriefScheduler:
    """
    Weekly engineering brief job scheduler stub.

    Extension point: replace _run_brief with a real AI brief generator
    when DeterministicBriefProvider (FND6) is wired up.
    """

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._path = self._root / ".venruk" / "store" / "brief_jobs.jsonl"
        self._lock = threading.Lock()

    def schedule_now(self, tenant_id: str) -> EngineeringBriefJob:
        import uuid

        job = EngineeringBriefJob(
            job_id=f"brief-{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            scheduled_at=datetime.now(UTC).isoformat(),
            status="pending",
        )
        self._save_job(job)
        thread = threading.Thread(target=self._run, args=(job,), daemon=True)
        thread.start()
        return job

    def list_recent(self, tenant_id: str, *, limit: int = 10) -> list[EngineeringBriefJob]:
        if not self._path.exists():
            return []
        rows: list[EngineeringBriefJob] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            if data.get("tenant_id") == tenant_id:
                rows.append(
                    EngineeringBriefJob(
                        job_id=str(data["job_id"]),
                        tenant_id=str(data["tenant_id"]),
                        scheduled_at=str(data["scheduled_at"]),
                        status=str(data["status"]),
                        brief_snapshot_id=data.get("brief_snapshot_id"),
                        error=data.get("error"),
                    )
                )
        return list(reversed(rows))[-limit:]

    def _run(self, job: EngineeringBriefJob) -> None:
        try:
            from venruk.contracts.snapshot import SnapshotStore

            snapshot = SnapshotStore(self._root).load_latest()
            brief_snapshot_id = snapshot.snapshot_id if snapshot else None
            completed = EngineeringBriefJob(
                job_id=job.job_id,
                tenant_id=job.tenant_id,
                scheduled_at=job.scheduled_at,
                status="completed",
                brief_snapshot_id=brief_snapshot_id,
            )
            self._save_job(completed)
        except Exception as exc:
            failed = EngineeringBriefJob(
                job_id=job.job_id,
                tenant_id=job.tenant_id,
                scheduled_at=job.scheduled_at,
                status="failed",
                error=str(exc)[:500],
            )
            self._save_job(failed)

    def _save_job(self, job: EngineeringBriefJob) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self._path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(job.to_dict()) + "\n")
