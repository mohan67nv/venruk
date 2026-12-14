# P-07 Wave 1 — Helm profiles + staging deploy — EXIT

**Status:** **COMPLETE**  
**Closed:** 2026-07-21  
**Start:** [WAVE1_START.md](./WAVE1_START.md)  
**Commit:** `06fe966`  
**Wave 2 start:** [WAVE2_START.md](./WAVE2_START.md)

---

## Exit checklist

| ID | Deliverable | Evidence |
|----|-------------|----------|
| P7-W1-01 | dev/staging/production Helm value profiles | `deploy/helm/venruk/values-*.yaml` |
| P7-W1-02 | Config env + health probes | `templates/_helpers.tpl`, cell deployments |
| P7-W1-03 | Staging deploy validate workflow | `.github/workflows/staging-deploy-validate.yml` |
| P7-W1-04 | Helm profile gate tests | `test_helm_profiles_p07_green.py` |

---

## Verification (green at exit)

```bash
uv run pytest tests/unit/platform/test_helm_profiles_p07_green.py -q
helm lint deploy/helm/venruk -f deploy/helm/venruk/values-staging.yaml
```

---

END
