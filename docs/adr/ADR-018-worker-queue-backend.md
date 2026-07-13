# ADR-018: Worker Queue Backend (P6-4)

**Status:** Accepted  
**Date:** 2026-07-01  
**Context:** P6-4 / ADR-013 external worker deferral

## Decision

1. Background intelligence jobs use a **`QueueBackend`** abstraction (`memory` default, `redis` optional).
2. **`JobOrchestrator`** enqueues jobs and executes via **`JobExecutor`** under `TenantContext`.
3. Worker modes via `VENRUK_WORKER_MODE`:
   - `inline` (default) — enqueue + immediate process (dev / unit tests)
   - `async` — enqueue + daemon thread
   - `consumer` — enqueue only; `venruk worker run` dequeues
4. Every **`JobRecord`** carries `tenant_id`; poll/get enforce `TenantIsolationGuard`.
5. New job types: `learning.snapshot`, `fleet.snapshot` (Enterprise hourly cron).

## Components

| Component | Path |
|---|---|
| Queue backend | `src/venruk/platform/queue_backend.py` |
| Job executor | `src/venruk/app/job_executor.py` |
| Orchestrator | `src/venruk/app/job_orchestrator.py` |
| Fleet scheduler | `src/venruk/fleet/scheduler.py` |
| Worker CLI | `src/venruk/cli/commands/worker.py` |

## References

- [ADR-013 Job Orchestration Seam](./ADR-013-job-orchestration-seam.md)
- [PHASE6_SPRINT_PLAN.md](../architecture/03-integration/PHASE6_SPRINT_PLAN.md)
