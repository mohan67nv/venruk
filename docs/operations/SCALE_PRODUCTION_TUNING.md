# Scale production tuning — pilot feedback (P6-15 / P6-E1)

**Owner:** Platform/infra  
**Input:** Design partner pilot metrics (repo count, scan p95, fleet staleness, compose p95)

## Tuning workflow

1. Export pilot metrics from outcome benchmark or fleet staleness monitor.
2. Run `tune_from_pilot_feedback()` with observed values.
3. Apply recommendations in order of priority (high → medium → low).
4. Re-run P6-5 scale regression gate after changes.

## Default thresholds

| Signal | Threshold | Action |
|---|---|---|
| Fleet repos | ≥ 500 | Enable org store sharding |
| Scan p95 | > 5 min | Incremental cache + hot index |
| Fleet staleness | > 2 h | Hourly snapshot scheduler |
| Compose p95 | > 500 ms | Adaptive cache TTL review |

## Example

```python
from venruk.platform.scale_tuning import tune_from_pilot_feedback

tune_from_pilot_feedback(
    repo_count=750,
    scan_p95_ms=320_000,
    fleet_staleness_hours=3.5,
    compose_p95_ms=420,
)
```

Evidence: `p6-15-scale-tuning.json`

## References

- [P6-5 scale proof](../architecture/03-integration/phase6/P6-5_SCALE_PROOF.md)
- [P6-2 incremental cache evidence](../architecture/03-integration/phase6/P6-2_EVIDENCE.md)
