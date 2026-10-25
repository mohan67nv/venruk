# P6-4 evidence — Worker queue + SaaS jobs (W35–36)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E2

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| Background job queue | `platform/queue_backend.py` (memory + Redis adapter) | ✅ |
| Job executor | `app/job_executor.py` (scan, analyze, snapshot) | ✅ |
| SaaS tenant job isolation | `tenant_id` on `JobRecord`, API + `TenantIsolationGuard` | ✅ |
| Hourly fleet snapshot | `fleet/scheduler.py`, `fleet.snapshot` job type | ✅ |
| Gen3 scheduled snapshots | `control_plane.schedule_learning_snapshot()` → queue | ✅ |
| Worker cell CLI | `venruk worker run` | ✅ |
| ADR-018 | `docs/adr/ADR-018-worker-queue-backend.md` | ✅ |

## Environment

| Variable | Values | Default |
|---|---|---|
| `VENRUK_QUEUE_BACKEND` | `memory`, `redis` | `memory` |
| `VENRUK_WORKER_MODE` | `inline`, `async`, `consumer` | `inline` |
| `VENRUK_REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |

## Tests

```bash
pytest tests/unit/app/test_job_queue_p6_4.py -v
```

## Next: P6-5

Store sharding strategy, 2000-repo synthetic proof, performance regression suite in CI.
