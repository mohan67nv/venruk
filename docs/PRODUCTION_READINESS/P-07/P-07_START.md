# P-07 — Cloud Platform — START

**Status:** **COMPLETE** ✅ — [SPRINT_EXIT.md](./SPRINT_EXIT.md)  
**Started:** 2026-07-21  
**Closed:** 2026-07-21  
**Master plan:** [§ P-07](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-07--cloud-platform)  
**P-06 Wave 5 exit:** [P-06/WAVE5_EXIT.md](../P-06/WAVE5_EXIT.md)

---

## Sprint goal

Deployable, observable, recoverable Kubernetes operations — Helm, metrics, backups, CI/CD release path.

---

## Wave tracker

| Wave | Focus | Status |
|------|-------|--------|
| 0 | Kickoff + INTEL-B2-7 telemetry ingest stub | ✅ [WAVE0_EXIT.md](./WAVE0_EXIT.md) |
| 1 | Helm profiles + staging deploy path | ✅ [WAVE1_EXIT.md](./WAVE1_EXIT.md) |
| 2 | Observability pack (Grafana/alerts) | ✅ [WAVE2_EXIT.md](./WAVE2_EXIT.md) |
| 3 | Backup/restore drill + air-gap bundle | ✅ [WAVE3_EXIT.md](./WAVE3_EXIT.md) |
| 4 | Release SBOM + evidence pipeline | ✅ [WAVE4_EXIT.md](./WAVE4_EXIT.md) |
| 5 | Secrets + Vault stub | ✅ [WAVE5_EXIT.md](./WAVE5_EXIT.md) |
| 6 | Security gate + Multi-AZ attestation | ✅ [WAVE6_EXIT.md](./WAVE6_EXIT.md) |

---

## Key paths

| Area | Path |
|------|------|
| Telemetry ingest port | `src/venruk/platform/telemetry_ingest.py` |
| Helm | `deploy/helm/venruk/` |
| Observability pack | `deploy/observability/` |
| Backup / air-gap | `scripts/backup/`, `scripts/release/` |
| Security gate | `scripts/ci/security-gate.sh`, `.github/workflows/security-gate.yml` |
| Production release | `.github/workflows/production-release.yml` |

---

## Verification

```bash
uv run pytest tests/unit/platform/test_*_p07_*_green.py -q
bash scripts/ci/security-gate.sh
make lint-gate format-check-gate
```

---

END
