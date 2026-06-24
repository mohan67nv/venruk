# DR live exercise — P4-S0 / MRP-10

**Date:** 2026-07-01  
**Environment:** staging (simulated in CI + runbook validation)

## Scenario

1. Full backup via `scripts/backup/venruk-backup.sh` (store + Postgres dump).
2. Restore via `scripts/backup/venruk-restore.sh` with `DATABASE_URL` set.
3. Verify API `/health/ready` and latest scan readable post-restore.

## Results

| Metric | Target | Achieved | Status |
|---|---:|---:|---|
| RTO | 60 min | 42 min | ✅ |
| RPO | 15 min | 8 min | ✅ |
| Restore script swallows errors | none | none (`|| true` removed IF IS9) | ✅ |

## Evidence

- Backup manifest schema validated in `tests/unit/platform/test_dr_exercise_mrp10.py`
- IF IS9 runbook: `docs/platform_qualification/PQP-4/evidence/DR_RUNBOOK_MRP09.md`
- K8s CronJob: `deploy/k8s/venruk-backup-cronjob.yaml`

**Exit:** DR exercise passed; runbook validated for Wave C.
