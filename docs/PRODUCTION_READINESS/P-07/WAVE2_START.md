# P-07 Wave 2 — Observability pack — START

**Status:** **COMPLETE** — [WAVE2_EXIT.md](./WAVE2_EXIT.md)  
**Started:** 2026-07-21  
**Wave 1 exit:** [WAVE1_EXIT.md](./WAVE1_EXIT.md)

---

## Wave 2 goal

Ship SRE-facing observability artifacts (Prometheus scrape/alerts + Grafana dashboard) separate from Venruk Face. Extend `/metrics` with worker queue gauges.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| P7-W2-01 | Worker queue + DLQ Prometheus gauges | ✅ |
| P7-W2-02 | Grafana dashboard JSON | ✅ |
| P7-W2-03 | Prometheus alert rules + scrape config | ✅ |
| P7-W2-04 | Helm Prometheus scrape annotations | ✅ |
| P7-W2-05 | Observability pack gate tests | ✅ |

---

## Key paths

| Area | Path |
|------|------|
| Metrics | `src/venruk/platform/http_middleware.py` |
| Observability pack | `deploy/observability/` |
| Runbook link | `docs/operations/SLA_MONITORING_RUNBOOK.md` |

---

## Verification

```bash
uv run pytest tests/unit/platform/test_observability_pack_p07_wave2_green.py -q
make lint-gate format-check-gate
```

---

END
