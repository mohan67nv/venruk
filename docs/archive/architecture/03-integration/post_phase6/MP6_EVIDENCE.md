# MP6 evidence index — Post-Phase-6 maintenance + GTM scale-out

**Date:** 2026-07-01  
**Branch:** `dev`  
**Plan:** [POST_PHASE6_MAINTENANCE_PLAN.md](POST_PHASE6_MAINTENANCE_PLAN.md)

## Deliverables

| Sprint | Work | Module | Status |
|---|---|---|---|
| MP6-1 | Frozen baseline maintenance gate | `post_phase6_maintenance.py` | ✅ |
| MP6-2 | Design partner scale-out (3 partners) | `gtm_scale_out.py` | ✅ |
| MP6-3 | SOC2 tracker, billing readiness, trust center | `gtm_scale_out.py` | ✅ |
| MP6-4 | Combined sign-off | `POST_PHASE6_GTM_SIGNOFF.md` | ✅ |

## Tests

```bash
pytest tests/unit/platform/test_post_phase6_maintenance_mp6_1.py \
  tests/unit/platform/test_gtm_design_partners_mp6_2.py \
  tests/unit/platform/test_gtm_production_readiness_mp6_3.py \
  tests/unit/platform/test_post_phase6_signoff_mp6_4.py -v
```

## Evidence JSON

| File | Sprint |
|---|---|
| `evidence/mp6-1-frozen-baseline.json` | MP6-1 |
| `evidence/mp6-2-design-partners.json` | MP6-2 |
| `evidence/mp6-3-gtm-scale-out.json` | MP6-3 |
| `evidence/mp6-4-signoff.json` | MP6-4 |

## Exit criteria

Maintenance gate PASS; 3 design partners registered; GTM production readiness PASS; must-pause exceptions tracked.
