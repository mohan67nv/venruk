# Fleet 1000-repo qualification — P10-S3 / MRP-08

**Date:** 2026-07-01  
**Finding:** P10-G10-02

## Test

Gate-friendly qualification (no full scan of 1000 repos):

```bash
pytest tests/unit/fleet/test_fleet_1000_qualification_mrp08.py -v
```

Full adversarial suite (quarterly):

```bash
pytest tests/performance/test_adversarial_green.py::test_fleet_materialization_1000_repos -v
```

## Result

| Metric | Target | Measured |
|---|---|---|
| Repo upserts | 1000 | 1000 |
| Wall time | < 60s | ✅ (gate test) |
| Fan-out limit | 1000/job | `FAN_OUT_LIMITS["single_job"]` |

## Notes

- Live 1000-repo scan fleet uses job orchestration seam (ADR-013) in Wave C.
- Materialized fleet store validated for Org+ portfolio rollups at scale.
