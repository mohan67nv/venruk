# Organization Learning Program — Sign-off

Version: 1.0  
Date: 2026-07-11  
Branch: `dev`  
Status: **Sprint OL-6 complete (Organization Learning GA)**

## Shipped phases

| Phase | Sprint | Status |
|---|---|---|
| L1 Outcome spine | OL-1 | Done |
| L2 Learning runs | OL-2 | Done |
| L3 Validation | OL-3 | Done |
| L4 Calibration | OL-4 | Done |
| L5 Wisdom | OL-5 | Done |
| L6 Publishing + Gen10 prep | OL-6 | Done |

## Strategy alignment

- Product Strategy Program 14 (OLP) implemented L1–L6 behind feature flags
- Consumes VPAS only: ENG-0004, ENG-0100, ENG-0207, ENG-0209, ENG-0305, Gen3 `LearningFabric`
- Zero new ENG-* capabilities; VPAS unchanged
- ENG-0900–0907 remain `missing` (Gen10 guard test green)
- Import law green (`tests/architecture/test_learning_import_law.py`)

## Gate tests

All `test_learning_phase_l1_green` … `l6_green` passing (50 tests).  
Architecture: `test_gen10_not_implemented_guard.py` green.

## Feature flags

| Flag | Default | Purpose |
|---|---|---|
| `product.learning` | ON | Whole program |
| `product.learning.calibration` | OFF | Calibration feedback into P12 confidence |
| `product.learning.wisdom` | OFF | Lesson distillation + reasoning enrichment |

## API surface

| Method | Route | Purpose |
|---|---|---|
| POST | `/v1/api/product/learning/outcomes` | Ingest outcome |
| GET | `/v1/api/product/learning/outcomes` | Outcome history |
| POST | `/v1/api/product/learning/seed` | Seed corpus ingest |
| POST | `/v1/api/product/learning/run` | Trigger learning run |
| GET | `/v1/api/product/learning/patterns` | Organization patterns |
| GET | `/v1/api/product/learning/validation` | Validation accuracy |
| GET | `/v1/api/product/learning/calibration` | Calibration model |
| GET | `/v1/api/product/learning/wisdom` | Wisdom lessons |
| GET | `/v1/api/product/learning/summary` | Learning summary |
| GET | `/v1/api/product/learning/organization` | Organization summary |
| GET | `/v1/api/product/learning/readiness` | Gen10 readiness report |
| GET | `/v1/api/product/learning/coverage` | Program coverage |

## CLI

`venruk learn` · `venruk organization`

## Acceptance criteria (program §27)

- [x] P12 outcomes ingested into Engineering Memory via `MemoryUpdateService`
- [x] Recommendation AND prediction validation loops closed
- [x] Calibration improves P12 confidence (closed-loop test OL-4)
- [x] Wisdom entries evidence-backed, falsifiable, org-scoped
- [x] Seed corpus ingested idempotently (OL-1)
- [x] Single memory store preserved; `LearningFabric` sole orchestrator
- [x] ENG-0900–0907 all still `missing` (Gen10 guard green)
- [x] Lessons published as P13 Knowledge Objects (`decision` type)
- [x] Gen10 readiness report published
- [x] Full test gate + import law green

## Gen10 readiness (program §28)

`GET /v1/api/product/learning/readiness` returns evidence volume, calibration
reliability, wisdom coverage, and Gen10 capability guard status for the Gen10
program charter. **Gen10 is NOT implemented** — readiness is prep only.

## Remaining (post-sign-off)

- Dogfood: one quarter of outcomes processed on venruk repo
- Enable `product.learning.calibration` and `product.learning.wisdom` in team profile
- Extend `venruk-learning-snapshot.yml` to invoke `venruk learn`
- Quarterly confidence reliability review from calibration metrics
