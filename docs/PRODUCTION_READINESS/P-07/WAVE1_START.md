# P-07 Wave 1 — Helm profiles + staging deploy — START

**Status:** **IN PROGRESS**  
**Started:** 2026-07-21  
**Wave 0 exit:** [WAVE0_EXIT.md](./WAVE0_EXIT.md)

---

## Wave 1 goal

Ship dev/staging/production Helm value profiles, wire config env + health probes into cell templates, and validate staging renders in CI.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| P7-W1-01 | `values-dev.yaml`, `values-staging.yaml`, `values-production.yaml` | ✅ |
| P7-W1-02 | Config env helper + health probes on API/dashboard | ✅ |
| P7-W1-03 | `staging-deploy-validate.yml` workflow | ✅ |
| P7-W1-04 | Helm profile gate tests | ✅ |

---

## Verification

```bash
helm lint deploy/helm/venruk -f deploy/helm/venruk/values-staging.yaml
helm template venruk-staging deploy/helm/venruk -f deploy/helm/venruk/values-staging.yaml
uv run pytest tests/unit/platform/test_helm_profiles_p07_green.py -q
```

---

END
