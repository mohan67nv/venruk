# PQP-2: Competitive Benchmark — Gap Audit

**Status:** Complete  
**Last updated:** 2026-06-27  
**Method:** Reject-first

---

## Reject-First Findings

| ID | Finding | Classification | Status |
|---|---|---|---|
| G2-01 | 6 of 7 competitors not runnable in qualification environment | V1 | Open |
| G2-02 | Semgrep auto rules detected 0 findings on medium fixture; Venruk detected 2 | Low | Informational |
| G2-03 | No manual FP sampling performed (requires human review panel) | V1 | Deferred |
| G2-04 | CodeRabbit/Sourcegraph require SaaS credentials | V1 | Documented |

---

## Summary

| Class | Count |
|---|---:|
| RC1 | 0 |
| V1 | 3 |
| V1.1 | 0 |
| Low | 1 |

---

## Recommendation

**Proceed (Conditional)** — RC1 = 0. Partial competitive evidence collected; full matrix requires extended qualification environment with SonarQube, CodeQL, Trivy, Snyk installed.
