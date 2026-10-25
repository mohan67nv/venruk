# Sprint P5-2 Gap Audit — Reject-First

**Sprint:** P5-2  
**Date:** 2026-06-27  
**Blueprint:** [PHASE5_ARCH_BLUEPRINT.md](PHASE5_ARCH_BLUEPRINT.md) v1.0.0 (FROZEN)  
**Method:** Compare sprint plan, blueprint, implementation, runtime, APIs, docs, tests.

---

## Round 1 — Initial omissions

| # | Area | Omission | Severity | Resolution |
|---:|---|---|---|---|
| 1 | Rule pack | No framework module | RC1 | ✅ `src/venruk/scanners/rulepack/` |
| 2 | Rule pack | No v2 plugin packs | RC1 | ✅ 8 packs, 18 rules |
| 3 | Scanner registry | No extended metadata | RC1 | ✅ `ScannerMetadataRegistry` |
| 4 | SBOM | No model/export abstraction | RC1 | ✅ `venruk.sbom` |
| 5 | SBOM | No `sbom` plugin | RC1 | ✅ pyproject + loader |
| 6 | CLI | No `venruk sbom export` | RC1 | ✅ Typer subcommand |
| 7 | Pipeline | Correlation used wrong Gen1 engine | RC1 | ✅ `pipeline/scan_correlation.py` |
| 8 | Tests | No P5-2 unit/integration tests | RC1 | ✅ 23 tests |
| 9 | Language matrix | Below 80% partial+ | RC1 | ✅ 8/10 primary langs |
| 10 | Performance | No foundation perf harness | RC1 | ✅ `test_p52_performance.py` |
| 11 | Docs | No gap audit / RC cert / completion | RC1 | ✅ This audit + siblings |
| 12 | Governance | PHASE_STATUS missing | RC1 | ✅ Created |
| 13 | E2E | No store + CLI validation | RC1 | ✅ Integration test |

---

## Round 1 — Sprint plan items (non-framework scope)

| # | Item (PHASE5_SPRINT_PLAN P5-2 table) | Status | Severity | Notes |
|---:|---|---|---|---|
| 14 | License policy engine v1 | ❌ Not implemented | V1 | Deferred to P5-3 (foundation sprint scope) |
| 15 | OWASP ZAP in CI | ❌ Not implemented | V1 | Deferred to P5-3 / pen-test track |
| 16 | SBOM export **from store** API | ⚠️ Partial | V1 | CLI exports from manifest parse; store replay P5-3 |
| 17 | REST API endpoint for SBOM | ❌ Not implemented | V1 | CLI public surface sufficient for P5-2 exit |

---

## Round 2 — Post-resolution verification

| Check | Result |
|---|---|
| Frozen packages modified (`intelligence/`, `fabric/`, `learning/`, `copilot/`) | ✅ No |
| Blueprint amended | ✅ No |
| Duplicate scanner logic | ✅ No |
| Trust propagation (PlatformVersion, Provenance, Confidence, Lifecycle, Scope, SHA-256) | ✅ Verified in rule trust + SBOM metadata |
| All P5-2 framework acceptance criteria | ✅ Demonstrated |
| Test suite green | ✅ 23/23 P5-2 tests |

---

## RC1 summary

| Round | RC1 count |
|---|---:|
| Round 1 (initial) | 13 |
| Round 2 (resolved) | **0** |

---

## Remaining V1 findings (non-blocking)

1. Store-backed SBOM export (`load scan → export`) — P5-3  
2. License policy engine v1 — P5-3  
3. OWASP ZAP CI integration — P5-3 / P5-6  
4. Rust/Kotlin/Swift partial+ packs — P5-3 rule expansion  

---

*Sprint P5-2 Gap Audit — RC1 = 0*
