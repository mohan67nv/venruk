# Engineering Knowledge Publishing Program — Sign-off

Version: 1.0  
Date: 2026-07-11  
Branch: `dev`  
Status: **Sprint KP-6 complete (K7 extended packs live)**

## Shipped phases

| Phase | Sprint | Status |
|---|---|---|
| K1 Knowledge Objects | KP-1 | Done |
| K2 Blueprint Engine | KP-2 | Done |
| K3 Reports | KP-3 | Done |
| K4 Passport + DNA | KP-3 | Done |
| K5 Publishing + Export | KP-4 | Done (first GA) |
| K6 Living Docs | KP-5 | Done |
| K7 Extended packs | KP-6 | Done |

## Strategy alignment

- Product Strategy Program 13 (EKPP) implemented K1–K7 behind feature flags
- Consumes VPAS only: ENG-0100, ENG-0406, ENG-0806, PC-01 identity, PC-02 narrative
- Zero new ENG-* capabilities; VPAS unchanged
- Import law green (`tests/architecture/test_knowledge_import_law.py`)

## Gate tests

All `test_knowledge_phase_k1_green` … `k7_green` passing (65 tests).

## Feature flags

| Flag | Default | Purpose |
|---|---|---|
| `product.knowledge` | ON | Whole program |
| `product.knowledge.sync` | OFF | Living documentation sync subscribers |
| `product.knowledge.external_targets` | OFF | External publish targets |
| `product.knowledge.due_diligence` | OFF | Investor due-diligence pack |

## API surface

| Method | Route | Purpose |
|---|---|---|
| POST | `/v1/api/product/knowledge/objects/generate` | Generate knowledge objects |
| GET | `/v1/api/product/knowledge/objects` | Query objects |
| POST | `/v1/api/product/knowledge/blueprints` | Generate blueprint |
| POST | `/v1/api/product/knowledge/reports` | Generate report |
| GET | `/v1/api/product/knowledge/passport` | Engineering Passport |
| POST | `/v1/api/product/knowledge/publish` | Publish artifact |
| POST | `/v1/api/product/knowledge/sync` | Documentation sync |
| GET | `/v1/api/product/knowledge/coverage` | Coverage + freshness dashboard |
| POST | `/v1/api/product/knowledge/onboard` | Onboarding pack |
| POST | `/v1/api/product/knowledge/due-diligence` | Due-diligence pack (flag-gated) |
| POST | `/v1/api/product/knowledge/compliance` | Compliance evidence pack |

## CLI

`venruk blueprint` · `venruk report` · `venruk passport` · `venruk publish` ·
`venruk sync` · `venruk onboard` · `venruk due-diligence`

## Acceptance criteria (program §27)

- [x] Knowledge Objects versioned, traceable to snapshot, evidence-grounded
- [x] Blueprint Engine composes ≥3 blueprint kinds from objects only
- [x] CTO + Executive reports reuse PC-02 narrative path (asserted)
- [x] Passport embeds PC-01 identity (no duplicate model — asserted)
- [x] All exports through ENG-0406/renderers (asserted)
- [x] Sync republishes only stale objects (hash-diff test)
- [x] Zero new ENG-*; VPAS untouched; import law green
- [x] Full test gate green

## Remaining (post-sign-off)

- Dogfood weekly architecture blueprint + CTO report on venruk repo
- Documentation freshness ≥95% on dogfood repo (operational metric)
- Program 14 (OLP) full learning wire replacing stub inbox
- External publish targets when `product.knowledge.external_targets` enabled
