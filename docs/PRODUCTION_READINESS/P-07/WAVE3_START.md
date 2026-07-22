# P-07 Wave 3 — Backup/restore drill + air-gap bundle — START

**Status:** **COMPLETE** — [WAVE3_EXIT.md](./WAVE3_EXIT.md)  
**Started:** 2026-07-21  
**Wave 2 exit:** [WAVE2_EXIT.md](./WAVE2_EXIT.md)

---

## Wave 3 goal

Prove filesystem store backup/restore round-trip and ship an offline air-gap release bundle (Helm + ops scripts + checksum manifest).

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| P7-W3-01 | Helm backup CronJob template + values | ✅ |
| P7-W3-02 | Filesystem restore drill script | ✅ |
| P7-W3-03 | Air-gap bundle build + verify scripts | ✅ |
| P7-W3-04 | DR + air-gap runbook links | ✅ |
| P7-W3-05 | Backup/air-gap gate tests | ✅ |

---

## Key paths

| Area | Path |
|------|------|
| Helm backup CronJob | `deploy/helm/venruk/templates/backup-cronjob.yaml` |
| Restore drill | `scripts/backup/run_restore_drill.sh` |
| Air-gap bundle | `scripts/release/build_airgap_bundle.sh`, `verify_airgap_bundle.sh` |
| DR runbook | `docs/operations/DR_RUNBOOK.md` |
| Air-gap guide | `docs/enterprise/air-gapped.md` |

---

## Verification

```bash
bash scripts/backup/run_restore_drill.sh
bash scripts/release/build_airgap_bundle.sh /tmp/venruk-airgap-test
uv run pytest tests/unit/platform/test_backup_airgap_p07_wave3_green.py -q
make lint-gate format-check-gate
```

---

END
