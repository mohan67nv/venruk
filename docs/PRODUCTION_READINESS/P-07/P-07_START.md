# P-07 — Cloud Platform — START

**Status:** **IN PROGRESS**  
**Started:** 2026-07-21  
**Master plan:** [§ P-07](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-07--cloud-platform)  
**P-06 Wave 5 exit:** [P-06/WAVE5_EXIT.md](../P-06/WAVE5_EXIT.md)

---

## Sprint goal

Deployable, observable, recoverable Kubernetes operations — Helm, metrics, backups, CI/CD release path.

---

## Wave tracker

| Wave | Focus | Status |
|------|-------|--------|
| 0 | Kickoff + INTEL-B2-7 telemetry ingest stub | ✅ Complete — [WAVE0_EXIT.md](./WAVE0_EXIT.md) |
| 1 | Helm profiles + staging deploy path | ✅ Complete — [WAVE1_EXIT.md](./WAVE1_EXIT.md) |
| 2 | Observability pack (Grafana/alerts) | ✅ Complete — [WAVE2_EXIT.md](./WAVE2_EXIT.md) |
| 3 | Backup/restore drill + air-gap bundle | ✅ In progress — [WAVE3_START.md](./WAVE3_START.md) |

---

## Wave 0 deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| INTEL-B2-7 | `TelemetryIngestPort` OTel-compatible stub | ✅ |
| P7-W0-01 | Live status → P-07 in progress | ✅ |
| P7-W0-02 | Observability design note linked | ✅ [OBSERVABILITY_INTEL_B2.md](./OBSERVABILITY_INTEL_B2.md) |

---

## Key paths

| Area | Path |
|------|------|
| Telemetry ingest port | `src/venruk/platform/telemetry_ingest.py` (re-exported from `observability.py`) |
| Health / metrics | `src/venruk/platform/health.py`, `http_middleware.py` |
| Helm | `deploy/helm/venruk/` |
| Release workflow | `.github/workflows/production-release.yml` |

---

## Verification

```bash
uv run pytest tests/unit/platform/test_telemetry_ingest_b2_green.py \
  tests/unit/platform/test_health_observability_mrp06.py -q
make lint-gate format-check-gate
```

---

END
