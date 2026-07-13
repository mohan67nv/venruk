"""P6-4 — Enterprise fleet snapshot scheduler (hourly cron hook)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.app.job_contracts import FleetSnapshotJob, JobRecord


@dataclass(frozen=True)
class FleetSnapshotSchedule:
    tenant_id: str
    org_id: str
    project_root: str
    repo_roots: tuple[str, ...] = ()
    cron: str = "0 * * * *"
    enabled: bool = True


class FleetSnapshotScheduler:
    """Control-plane hook for hourly Enterprise fleet snapshots."""

    HOURLY_CRON = "0 * * * *"

    def schedule_hourly_snapshot(
        self,
        schedule: FleetSnapshotSchedule,
        *,
        fleet_registry_path: str = "",
    ) -> JobRecord:
        from venruk.app.job_orchestrator import get_job_orchestrator

        job = FleetSnapshotJob(
            tenant_id=schedule.tenant_id,
            org_id=schedule.org_id,
            project_root=schedule.project_root,
            repo_roots=schedule.repo_roots,
            fleet_registry_path=fleet_registry_path,
            cron=schedule.cron or self.HOURLY_CRON,
        )
        return get_job_orchestrator().submit_fleet_snapshot(job)

    def schedule_hourly(
        self,
        tenant_id: str,
        org_id: str,
        project_root: Path | str,
        *,
        repo_roots: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        schedule = FleetSnapshotSchedule(
            tenant_id=tenant_id,
            org_id=org_id,
            project_root=str(Path(project_root).resolve()),
            repo_roots=repo_roots,
            cron=self.HOURLY_CRON,
        )
        record = self.schedule_hourly_snapshot(schedule)
        return {
            "tenant_id": tenant_id,
            "org_id": org_id,
            "cron": self.HOURLY_CRON,
            "job_id": record.job_id,
            "status": record.status.value,
            "job_type": record.job_type,
        }
