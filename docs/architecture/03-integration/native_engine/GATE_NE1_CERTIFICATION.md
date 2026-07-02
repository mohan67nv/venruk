# GATE-NE1 Certification — Native Engine Benchmark

**Sprint:** NE-7  
**Status:** ✅ **PASS**  
**Date:** 2026-07-01

---

## Certification summary

| Criterion | Target | Result |
|---|---|---|
| Unified corpus | ≥100 vulnerable samples | ✅ **116** |
| Native recall | ≥90% | ✅ **100%** |
| FP panel | ≤15% | ✅ **0%** (9-panel) |
| Design partner FP panel | ≤15% | ✅ **0%** (3-panel) |
| Reachability hook attach | ≥80% auth/AI/JS | ✅ **100%** |
| JS/TS native recall | ≥60% or compose badge | ✅ **100%** native |
| Taint path coverage | measured | ✅ 100% on CC-TNT fixtures |
| Cumulative NE gates | NE-G1…NE-G39 | ✅ **39/39** |

---

## Corpus composition (manifest v6)

| Domain | Manifest | Samples |
|---|---|---:|
| OWASP core | `manifest.json` v6 | 116 vulnerable |
| Auth/IDOR | merged | CC-AUTH-* |
| API security | merged | CC-API-* |
| AI trust | merged | CC-AI-* |
| Privacy | merged | CC-PRV-* |
| Logic | merged | CC-LOGIC-* |
| Infrastructure | merged | CC-INFRA-* |
| JavaScript/TS | `js_manifest.json` | 10 vulnerable |

**Harness:** `tests/benchmark/scanner/metrics.py` → `gate_ne1_report()`  
**Evidence JSON:** `evidence/ne-7-gate-ne1-benchmark.json`

---

## Honest limits

- **Java/Go:** beta line rules only — compose with CodeQL/Semgrep for production depth
- **Cross-file taint:** Phase 1 local flows; GA-3A reachability badges on auth/AI surfaces
- **Performance SLA:** monorepo <5 min validated in Phase 6; re-run on each release via MP6 extension

---

## Maintenance

Re-run GATE-NE1 on every production release:

```bash
pytest tests/benchmark/scanner/test_gate_ne1.py tests/unit/platform/test_native_engine_gates_ne_7.py -q
python -c "from venruk.platform.native_engine_blueprint_audit import write_ne7_evidence; write_ne7_evidence()"
```

---

## Next sprint

**NE-8:** Launch RC, compose packs, competitive matrix certification
