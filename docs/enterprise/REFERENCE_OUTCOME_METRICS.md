# Reference customer outcome metrics (P6-16 / P6-E6)

**Partner:** Design Partner A (anonymized fintech pilot)  
**Source:** [PILOT_CASE_STUDY.md](../enterprise/PILOT_CASE_STUDY.md)

## Before / after metrics

| Metric | Baseline | End state | Improvement |
|---|---:|---:|---:|
| PR review time (governed findings) | 45 min | 31 min | **−31%** |
| Developer NPS | — | 42 | Target ≥ 40 |
| Fleet repos | 0 | 12 | Target ≥ 10 |

## Benchmark widget

Design partner opt-in enables anonymized cohort contribution. Widget headline:

> Repos like yours improved X% on pr review minutes

Verification:

```python
from venruk.saas.reference_outcome_metrics import verify_benchmark_widget_live
verify_benchmark_widget_live(project_root=".")
```

Evidence: `p6-16-outcome-benchmark-widget.json`

## References

- [P6-9 outcome benchmark](./P6-9_EVIDENCE.md)
- [REFERENCE_CASE_STUDY_TEMPLATE.md](../enterprise/REFERENCE_CASE_STUDY_TEMPLATE.md)
