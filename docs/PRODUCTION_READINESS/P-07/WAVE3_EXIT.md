# P-07 Wave 3 — Backup/restore drill + air-gap bundle — EXIT

**Status:** **COMPLETE**  
**Closed:** 2026-07-21  
**Start:** [WAVE3_START.md](./WAVE3_START.md)  
**Commit:** `4eb209f`  
**Wave 4 start:** [WAVE4_START.md](./WAVE4_START.md)

---

## Exit checklist

| ID | Deliverable | Evidence |
|----|-------------|----------|
| P7-W3-01 | Helm backup CronJob template + values | `templates/backup-cronjob.yaml` |
| P7-W3-02 | Filesystem restore drill script | `scripts/backup/run_restore_drill.sh` |
| P7-W3-03 | Air-gap bundle build + verify scripts | `scripts/release/build_airgap_bundle.sh` |
| P7-W3-04 | DR + air-gap runbook links | `DR_RUNBOOK.md`, `air-gapped.md` |
| P7-W3-05 | Backup/air-gap gate tests | `test_backup_airgap_p07_wave3_green.py` |

---

## Verification (green at exit)

```bash
bash scripts/backup/run_restore_drill.sh
uv run pytest tests/unit/platform/test_backup_airgap_p07_wave3_green.py -q
```

---

END
