# MRP-09 evidence — Wave C start

**Date:** 2026-07-01  
**Branch:** `dev`

## Deliverables

| Track | Evidence | Status |
|---|---|---|
| IF IS7 cache | `workspace/cache.py`, scan L1 cache, ETag | ✅ |
| IF IS8 async start | `app/job_orchestrator.py`, `POST /jobs/workspace` 202 | ✅ |
| IF IS9 backup | backup scripts, CronJob, DR runbook | ✅ |
| P5-S0 memory | `PQP-5/evidence/memory/` | ✅ |
| ES7 governance | `GOVERNANCE_BUYER_GUIDE.md`, policy templates | ✅ |
| P3-S4 survey | `survey-v2.json` + protocol | ✅ frozen |
| P9-S1 doc hygiene | `structure.md`, xref audit | ✅ |

## Tests

```bash
pytest tests/unit/workspace/test_workspace_cache_mrp09.py \
  tests/unit/store/test_scan_l1_cache_mrp09.py \
  tests/unit/app/test_job_orchestrator_mrp09.py \
  tests/unit/dashboard/test_workspace_etag_mrp09.py \
  tests/unit/platform/test_backup_restore_mrp09.py -v
```
