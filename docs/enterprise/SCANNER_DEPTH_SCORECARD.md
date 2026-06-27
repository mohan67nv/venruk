# Scanner Depth Scorecard — Wave A Baseline (MRP-01)

**Date:** 2026-06-27  
**ADR:** [ADR-010 Scanner Baseline First](../adr/ADR-010-scanner-baseline-first.md)  
**Gate target:** GATE-A1 — native recall ≥60% OR composed ≥80%

---

## Native SAST coverage

| Category | Rule IDs (sample) | Python | JS/TS | Java | Go |
|---|---|:---:|:---:|:---:|:---:|
| Hardcoded secrets | CC-CRY-001…003 | ✅ | ✅ | 🔴 MRP-03 | 🔴 MRP-03 |
| Injection (pattern) | CC-INJ-001…004 | ✅ | ✅ | 🔴 | 🔴 |
| Taint (local) | CC-TNT-001…005 | ✅ Phase 1 | 🔴 | 🔴 | 🔴 |
| TLS/SSL | CC-TLS-* | ✅ | — | — | — |
| Weak crypto | CC-CRY-003 | ✅ | ✅ | — | — |

**Python rule count:** 60+ (see `src/venruk/scanners/sast/`)

---

## OWASP benchmark corpus (MRP-01)

| Sample | Expected rules | Harness |
|---|---|---|
| hardcoded_secret.py | CC-CRY-001 | `tests/benchmark/scanner/` |
| sql_injection_concat.py | CC-INJ-001 | manifest-driven pytest |
| command_injection.py | CC-INJ-004 | |
| insecure_deserialization.py | CC-INJ-011 | |
| path_traversal.py | CC-INJ-007 | |
| weak_hash_md5.py | CC-CRY-003 | |

Run: `pytest tests/benchmark/scanner/ -v`  
Full report: `python tests/benchmark/run_benchmark.py tests/benchmark/scanner/vulnerable_samples`

---

## Fixture recall (PQP-1)

| Fixture | Pre-MRP-01 | Post-MRP-01 seed | Target |
|---|---:|---:|---|
| medium-python-app | ≥2 findings | — | Stable |
| large-python-app | **0** | **≥3** (seed_vulnerabilities.py) | MRP-02 audit |

---

## Composed mode (OSS hub — MRP-04)

| Runner | Status | Sprint |
|---|---|---|
| Semgrep | Design | MRP-03 |
| `--with semgrep` | Ship | MRP-04 |
| SARIF import | Wave B | MRP-07 |

---

## Next actions (MRP-02)

1. Expand OWASP pack to 20+ samples  
2. Publish recall delta after each sprint  
3. Java/Go beta rules (MRP-03–04)
