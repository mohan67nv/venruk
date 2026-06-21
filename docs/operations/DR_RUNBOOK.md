# Disaster recovery runbook (MRP-09 / IF IS9)

**RPO target:** 24 hours (nightly CronJob)  
**RTO target:** 4 hours (Team+ single-region)

## Backup

Automated via K8s CronJob `deploy/k8s/backup-cronjob.yaml` or manual:

```bash
VENRUK_PROJECT_ROOT=/data DATABASE_URL=postgresql://... \
  ./scripts/backup/venruk-backup.sh /backups/manual-$(date +%Y%m%d)
```

Optional off-site: set `VENRUK_BACKUP_S3_URI=s3://bucket/venruk-backups`.

## Restore

```bash
VENRUK_PROJECT_ROOT=/data DATABASE_URL=postgresql://... \
  ./scripts/backup/venruk-restore.sh /backups/venruk-YYYYMMDD-HHMMSS
```

Restore fails fast when a DB dump exists but `DATABASE_URL` is unset (no silent `|| true`).

## Verification

```bash
pytest tests/unit/platform/test_backup_restore_mrp09.py -v
```

## Chaos / atomic writes

Store atomic write chaos coverage: `tests/integration/store/` (SG-6 follow-up in MRP-10).
