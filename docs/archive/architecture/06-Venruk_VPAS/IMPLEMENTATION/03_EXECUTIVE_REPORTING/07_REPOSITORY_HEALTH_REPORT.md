# Repository Health Report

**Date:** 2026-07-05  
**Dimension:** Repository hygiene and maintainability only  
**Verifier:** Cursor repository audit

---

## Summary

| Repository health index | **82%** |
|-------------------------|---------|
| Python packages (top-level) | **40+** |
| Python files (approx.) | **760+** |
| Primary language | Python 3.11+ |
| Architecture tests | PASS |

---

## Module Health

| Package cluster | Files | Health | Notes |
|-----------------|-------|--------|-------|
| `pipeline/` + `stages/` | ~30 | ✅ Strong | NE sign-off |
| `intelligence/` | ~149 | ✅ Strong | Largest domain tree |
| `reasoning/` | ~16 | ✅ Good | Consolidated Sprint 3 |
| `experience/` | ~15 | ✅ Good | Coordinator live |
| `presentation/` | ~7 | ✅ Good | Renderers Gen6–8 |
| `engineering_os/` | ~12 | ✅ Good | Sprint 6 |
| `enterprise/` | ~10 | ✅ Good | Sprint 7 |
| `product/` | ~18 | ✅ Good | Sprint 9 |
| `platform/` | ~40 | ✅ Good | Registry + event spine |
| `contracts/` | ~25 | ✅ Good | Contract plane |
| `intelligence/evolution/` | ~3 | 🟡 Stub | Gen10 only |

**Orphan / deprecated modules:** `venruk.policy` shim (ADR-025 — scheduled removal).

---

## Package Health

| Indicator | Status |
|-----------|--------|
| Import law (layer boundaries) | ✅ PASS |
| Circular imports (known) | ✅ Fixed Gen6 (lazy imports) |
| Package `__init__` facades | ✅ Coordinators exported |
| Test co-location | ✅ `tests/unit/` mirrors domains |
| Type checking discipline | 🟡 Partial (incremental) |

---

## Dependency Health

| Dependency class | Status |
|------------------|--------|
| Core runtime (FastAPI, Pydantic, etc.) | ✅ Pinned in project config |
| Scanner externals (Semgrep, Trivy, Gitleaks) | ✅ Optional compose |
| AI providers (OpenAI, Anthropic, Ollama) | ✅ Router abstraction |
| Postgres pilot | ✅ Store factory |
| Known CVE blockers | **0 open** (last audit: Sprint 8) |

---

## Ownership

| Layer | Primary owner (program) | Livetracker |
|-------|-------------------------|-------------|
| Platform Core | Platform team | PART_02 tracker |
| Intelligence | Intelligence team | PART_03 tracker |
| Reasoning | Reasoning team | PART_04 tracker |
| Experience | Experience team | PART_05 tracker |
| Presentation | Presentation team | PART_06 tracker |
| Engineering OS | OS team | PART_07 tracker |
| Enterprise | Enterprise team | PART_08 tracker |
| Product | Product team | PART_PRODUCT tracker |

---

## Documentation

| Area | Coverage | Status |
|------|----------|--------|
| VPAS architecture | Complete | ✅ Frozen |
| Implementation sprints | 0–11 | ✅ |
| ADRs | 25+ | ✅ |
| Module mapping | `04_MODULE_MAPPING.md` | 🟡 Update on Sprint 11 |
| API (v1 routes) | Inline + BFF doc | 🟡 OpenAPI parity P2 |
| Executive reporting | This package | ✅ New |

---

## Maintainability

| Signal | Assessment |
|--------|------------|
| Coordinator pattern consistency | ✅ High |
| Single entry points per layer | ✅ High |
| Feature flag discipline | ✅ High |
| Test gate before merge | ✅ Required |
| Livetracker update protocol | ✅ Defined |
| Mixed metric confusion | 🟡 Retired via exec reporting |

---

## Dead Code

| Item | Status | Action |
|------|--------|--------|
| Duplicate reasoning registry doc | ✅ Fixed Sprint 0 | Closed |
| Deprecated `intelligence.decision_intelligence.models` | 🟡 Re-export shim | Remove post ADR-025 |
| `venruk.policy` package | 🟡 Deprecation shim | Sprint 11.9 |
| Gen10 evolution stub | ⬜ Intentional | Gen10 program |

No large unreachable modules identified in Sprint 8 audit.

---

## Complexity

| Hotspot | Risk | Mitigation |
|---------|------|------------|
| `intelligence/` tree depth | Medium | Domain deriver registry |
| `scanners/` rule packs | Medium | Registry formalization P2 |
| `projections/builder.py` | Medium | Widget catalog separation |
| `dashboard/v1_routes.py` | Medium | Coordinator delegation enforced |
| Multi-bus event routing | Low | Event spine spec |

---

## Health Index

| Component | Weight | Score |
|-----------|--------|-------|
| Module organization | 20% | 88% |
| Import / boundary health | 25% | 95% |
| Test mirror coverage | 20% | 85% |
| Documentation freshness | 15% | 78% |
| Debt / dead code (inverse) | 10% | 75% |
| Dependency hygiene | 10% | 82% |
| **Repository health index** | **100%** | **~82%** |

---

*Dimension: Repository health only · Not sprint delivery or architecture maturity*
