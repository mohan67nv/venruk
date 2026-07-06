# NE-7 Evidence — GATE-NE1 Benchmark Certification

**Sprint:** NE-7 (Weeks 13–14)  
**Status:** ✅ **PASS**  
**Date:** 2026-07-01

---

## Exit criteria

| Criterion | Target | Result |
|---|---|---|
| Corpus expansion | 40 → 100+ | ✅ **116** vulnerable (manifest v6) |
| GATE-NE1 recall | ≥90% | ✅ **100%** |
| FP panel | ≤15% | ✅ **0%** |
| Design partner FP | ≤15% | ✅ **0%** |
| Reachability attach | ≥80% CRITICAL auth/AI/JS | ✅ **100%** |
| JS/TS recall | ≥60% or compose | ✅ **100%** native |
| Scorecard v2 | published | ✅ `SCANNER_DEPTH_SCORECARD.md` |
| NE gates | 39/39 cumulative | ✅ NE-G1…NE-G39 |

---

## Deliverables

| Artifact | Path |
|---|---|
| Manifest v6 | `tests/benchmark/scanner/manifest.json` |
| GATE-NE1 manifest | `tests/benchmark/scanner/gate_ne1_manifest.json` |
| JS corpus | `tests/benchmark/scanner/js_manifest.json` |
| Metrics harness | `tests/benchmark/scanner/metrics.py` → `gate_ne1_report()` |
| Build script | `tests/benchmark/scanner/build_manifest_v6.py` |
| Certification | `native_engine/GATE_NE1_CERTIFICATION.md` |
| Evidence JSON | `native_engine/evidence/ne-7-gate-ne1-benchmark.json` |
| Scorecard v2 | `docs/enterprise/SCANNER_DEPTH_SCORECARD.md` |

---

## Next sprint

**NE-8:** Launch RC, compose packs, `NATIVE_ENGINE_RC_CERTIFICATION.md`
