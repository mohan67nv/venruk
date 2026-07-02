# NE-1 Evidence — Blueprint Freeze + Corpus v5

**Sprint:** NE-1 (Weeks 1–2)  
**Status:** ✅ **PASS**  
**Date:** 2026-07-01

---

## Exit criteria

| Criterion | Target | Result |
|---|---|---|
| Blueprint frozen | v1.0.0 | ✅ |
| ADR-024 | Accepted | ✅ |
| OWASP corpus | ≥40 samples | ✅ **40** vulnerable + 2 FP panel |
| Recall on v5 | ≥90% | ✅ **100%** (harness v2) |
| FP panel | ≤15% | ✅ **0%** (2/2 quiet) |
| CC-HDR-* | 4 Python + JS | ✅ CC-HDR-001…004, CC-HDR-JS-001 |
| CC-PRV-* starter | 2 rules | ✅ CC-PRV-001…002 |
| Blueprint omissions | 0 | ✅ reject-first audit |
| NE gates | 7/7 | ✅ NE-G1…NE-G7 |

---

## Deliverables

| Artifact | Path |
|---|---|
| ADR-024 | `docs/adr/ADR-024-native-engine-2031-extension.md` |
| Header rules | `src/venruk/scanners/sast/rules/header_injection.py` |
| JS header rules | `src/venruk/scanners/sast/rules/header_injection_js.py` |
| Privacy rules | `src/venruk/scanners/sast/rules/privacy.py` |
| Corpus runner | `src/venruk/scanners/sast/corpus_runner.py` |
| Manifest v5 | `tests/benchmark/scanner/manifest.json` |
| Gates | `src/venruk/platform/native_engine_gates.py` |
| Blueprint audit | `src/venruk/platform/native_engine_blueprint_audit.py` |
| Evidence JSON | `native_engine/evidence/ne-1-benchmark.json` |

---

## Benchmark snapshot

Run: `PYTHONPATH=src python -c "from venruk.platform.native_engine_blueprint_audit import write_ne1_evidence; write_ne1_evidence()"`

---

## Next sprint

**NE-2:** `CC-AUTH-*` — authentication & authorization (10+ rules)
