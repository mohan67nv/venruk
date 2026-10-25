# MRP-13 evidence — Wave D start (W25–26)

**Date:** 2026-07-01  
**Branch:** `dev`

## Deliverables

| Track | Evidence | Status |
|---|---|---|
| P4-S2 SSO production | `sso_policy.py`, logout, SSO API routes, `test_sso_production_mrp13.py` | ✅ |
| P7-S1 pen test exec | `PENTEST_REPORT.md`, `pentest-exec-summary.json`, bandit CI | ✅ |
| P8-S4 pilot metrics | `pilot_metrics.py`, case study, `pilot-metrics-mrp13.json` | ✅ |
| ES12 POC kit | `POC_PLAYBOOK.md`, ROI, learning cold-start, finding export | ✅ |
| P10-S4 gates verify | `phase6_gates.py`, `PQP6_PHASE6_GATES_REPORT.md` | ✅ 7/7 |

## Tests

```bash
pytest tests/unit/saas/test_sso_production_mrp13.py \
  tests/unit/platform/test_phase6_gates_mrp13.py \
  tests/unit/platform/test_pilot_metrics_mrp13.py \
  tests/unit/platform/test_pentest_evidence_mrp13.py \
  tests/unit/integrations/test_finding_export_mrp13.py -v
```

## Deferred to MRP-14

- P7-S2 SSO security review sign-off
- ES11 SOC 2 progress + case study polish
- PQP 1–5 re-run
- AR AS12 architecture clearance doc
