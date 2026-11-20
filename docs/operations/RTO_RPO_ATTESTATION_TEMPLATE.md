# RTO / RPO attestation template (P-07 Wave 6)

**Customer:** ____________________  
**Environment:** production / staging  
**Date:** ____________________  
**Owner:** ____________________

## Targets

| Metric | Target | Measured |
|--------|--------|----------|
| **RPO** (max data loss) | 24 hours | ______ |
| **RTO** (max downtime) | 4 hours | ______ |

## Evidence

| Control | Reference | Result |
|---------|-----------|--------|
| Nightly backup CronJob | `deploy/helm/venruk/templates/backup-cronjob.yaml` | ☐ Pass |
| Restore drill (filesystem) | `scripts/backup/run_restore_drill.sh` | ☐ Pass |
| Restore drill (staging DB) | [DR_RUNBOOK.md](./DR_RUNBOOK.md) | ☐ Pass / N/A |
| Multi-AZ cell spread | [MULTI_AZ_DEPLOYMENT.md](./MULTI_AZ_DEPLOYMENT.md) | ☐ Pass |
| Observability alerts | `deploy/observability/prometheus/alerts/venruk.yaml` | ☐ Pass |

## Drill log

**Restore drill date:** ____________________  
**Backup artifact:** ____________________  
**Time to ready (`/health/ready`):** ______ minutes  
**Data integrity check:** ____________________

## Sign-off

| Role | Name | Signature | Date |
|------|------|-----------|------|
| Platform engineering | | | |
| On-call lead | | | |
| Customer SRE (optional) | | | |

---

END
