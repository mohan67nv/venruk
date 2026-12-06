# P-07 Wave 5 — Secrets + Vault stub — START

**Status:** **COMPLETE** — [WAVE5_EXIT.md](./WAVE5_EXIT.md)  
**Started:** 2026-07-21  
**Wave 4 exit:** [WAVE4_EXIT.md](./WAVE4_EXIT.md)

---

## Wave 5 goal

Helm `envFrom.secretRef` for all cells, dev Secret template, rotation runbook, Vault integration stub.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| P7-W5-01 | Helm secrets template + values | ✅ |
| P7-W5-02 | Cell deployments consume secretRef | ✅ |
| P7-W5-03 | Secrets rotation runbook | ✅ |
| P7-W5-04 | Vault integration stub | ✅ |
| P7-W5-05 | Secrets gate tests | ✅ |

---

## Verification

```bash
uv run pytest tests/unit/platform/test_secrets_helm_p07_wave5_green.py -q
helm template venruk-dev deploy/helm/venruk -f deploy/helm/venruk/values-dev.yaml
```

---

END
