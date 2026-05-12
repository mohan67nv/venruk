# Scanner Baseline v1 (MRP-02 / ES1)

**Date:** 2026-06-27  
**Corpus:** `tests/benchmark/scanner/vulnerable_samples/` (13 samples)  
**Gate:** recall ≥ 40% (v1) — **100% achieved** on manifest samples

---

## OWASP Python corpus results

| Metric | v1 target | MRP-02 actual |
|---|---:|---:|
| Samples | 13 | 13 |
| Sample hit rate (recall) | ≥ 40% | **100%** |
| CI gate | `pytest tests/benchmark/scanner/` | ✅ green |
| Precision (manifest) | ≥ 95% | 100% (no extra rules required) |

## Rule coverage (manifest)

| Rule ID | Category | Samples |
|---|---|---|
| CC-CRY-001 | Hardcoded secret | 1 |
| CC-CRY-003 | Weak crypto | 1 |
| CC-INJ-001 | SQL injection | 3 |
| CC-INJ-004 | Command injection | 1 |
| CC-INJ-006 | Code exec (eval) | 1 |
| CC-INJ-007 | Path traversal | 1 |
| CC-INJ-009 | SSRF | 1 |
| CC-INJ-010 | XXE | 1 |
| CC-INJ-011 | Pickle deserialization | 1 |
| CC-INJ-012 | YAML unsafe load | 1 |
| CC-INJ-013 | Open redirect | 1 |

**Active rule IDs in manifest:** 11 distinct rules across 13 samples.

---

## Fixture recall (PQP-1 cross-ref)

| Fixture | Findings (MRP-02) | Notes |
|---|---:|---|
| medium-python-app | 2 | Stable baseline |
| large-python-app | ≥ 1 | seed_vulnerabilities.py (MRP-01) |

---

## Taint tracking (ES2 start)

Phase T1 engine exists in `src/venruk/scanners/sast/taint.py`. MRP-03 expands taint corpus and recall lift target (+20pp → 60%).

---

## Next (MRP-03)

- Taint T1 benchmark delta
- Java/Go beta fixtures
- Recall gate raised toward GATE-A1 (60% native)
