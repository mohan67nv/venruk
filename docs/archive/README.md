# Documentation Archive

Date: 2026-07-13  
Policy: **Preserve everything — nothing deleted.** Archived folders were moved here to reduce AI indexing token consumption while keeping development-critical documentation in the active `docs/` tree.

Archived content is **excluded from Cursor AI indexing** via `.cursorignore` (`docs/archive/**`). Files remain in git history and on disk for audit, procurement, and historical reference.

---

## Why this archive exists

| Objective | How archive helps |
|---|---|
| Reduce AI token consumption | Removes ~1,500 historical files from the indexed corpus |
| Reduce unnecessary indexing | Sprint evidence, PQP JSON, vision/roadmap prose no longer surface in `@docs` context |
| Preserve development-critical docs | Active tree retains ADRs, architecture specs, API, engineering, ops, standards |
| No data loss | `git mv` preserves history; paths mirrored under `docs/archive/` |

---

## Top-level archived folders

| Archived path | Category | Reason |
|---|---|---|
| `ClaudeSuggestion/` | Temporary | AI-generated sprint suggestions — not canonical docs |
| `FIX/` | Temporary | Scratch fix notes |
| `GEN1-GEN9_NATIVE_SPRINT_JUNE_28/` | Legacy GEN | Historical GEN1–GEN9 native sprint documentation |
| `platform_improvement/` | Historical program | Completed platform improvement waves and executive reports |
| `platform_qualification/` | Platform qualification | Full PQP-1…PQP-10 program, evidence, fixtures, scripts |
| `PRODUCT_STRATEGY/` | Product strategy | Vision, roadmaps, competitive analysis, program sign-offs |
| `prompts/` | Agent prompts | VPAS/implementation prompts — not user-facing documentation |
| `roadmap/` | Roadmap | Product/platform roadmap documents |
| `TEST_IMPORTANT/` | Scratch notes | Working drafts (VPAS mmd, Gen8–9 evolution notes) |
| `validation/` | Validation reports | Phase validation plans and reports |
| `vision/` | Vision | Long-term vision, competitive position, Gen5–Gen10 evolution |

---

## Architecture subfolders archived

| Archived path | Category | Reason |
|---|---|---|
| `architecture/02-generations/` | Legacy GEN | GEN4 generational architecture freeze artifacts |
| `architecture/03-integration/phase5/` | Historical sprint | Phase 5 integration sprint documentation |
| `architecture/03-integration/phase6/` | Historical sprint | Phase 6 integration sprint + gate evidence |
| `architecture/03-integration/post_phase6/` | Historical program | Post-phase-6 maintenance and GTM program |
| `architecture/05-Gen(5)/` | Legacy GEN | GEN5 documentation |
| `architecture/06-Venruk_VPAS/IMPLEMENTATION/` | Sprint tracking | VPAS gap matrix, sprint plans, audits — not canonical PART_* specs |
| `architecture/06-Venruk_VPAS/PART_09_FUTURE_EVOLUTION/` | Vision / roadmap | Future evolution and Gen10 transition (vision, not current architecture) |

**Still active (not archived):** `architecture/06-Venruk_VPAS/PART_01`–`PART_08`, `PRODUCT_CAPABILITIES`, `05-face`, `05-face(B)`, `00-platform`, `01-core`, `04-product`, `contracts`, `03-integration/native_engine` (specs only).

---

## Enterprise subfolders archived

| Archived path | Category | Reason |
|---|---|---|
| `enterprise/benchmarks/` | Benchmark reports | Scanner benchmark comparison collateral |
| `enterprise/sales/` | Sales collateral | Pilot kits, pricing, launch materials |

**Still active:** deployment guides, compose packs, governance, integration catalog at `docs/enterprise/`.

---

## Root-level files archived (`_root/`)

| File | Category | Reason |
|---|---|---|
| `implementation_plan.md` | Historical implementation | Superseded implementation plan |
| `ROADMAP.md` | Roadmap | Product roadmap |
| `future_native_engine_plans.md` | Vision / roadmap | Future engine planning |
| `MVP_CAPABILITES.md` | Historical snapshot | MVP capability snapshot |
| `GA3B_ENTERPRISE_SCALE_ARCHITECTURE_REVIEW.md` | Historical report | GA architecture review |
| `GA4_PERSISTENT_INTELLIGENCE_CLI_ARCHITECTURE.md` | Historical report | GA architecture design |
| `RC1_READINESS_AUDIT.md` | Release readiness | RC1 audit |
| `RC1_RELEASE_REPORT.md` | Release readiness | RC1 release report |
| `V1_PRODUCTION_READINESS_REVIEW.md` | Release readiness | V1 production review |
| `V1_RELEASE_CONSENSUS_REVIEW.md` | Release readiness | V1 consensus review |
| `V1_RELEASE_READINESS_REVIEW.md` | Release readiness | V1 readiness review |
| `V1_RELEASE_VERIFICATION.md` | Release readiness | V1 verification |
| `PQP_MASTER_REPORT.md` | Platform qualification | PQP master summary |
| `FORTUNE500_CHALLENGE_REVIEW.md` | Challenge report | External challenge review |
| `P0.7_GRAPH_SCOPE_AUDIT.md` | Validation report | Graph scope audit |
| `RISK4_GA3A_OBSERVABILITY_VERIFICATION.md` | Validation report | Observability verification |
| `new_idea_2.md`, `new_idea_june25.md` | Scratch notes | Ideation notes |
| `mental_model_important.txt` | Scratch notes | Working mental model notes |

---

## What remains indexed (active `docs/` tree)

- `adr/` — Architecture Decision Records
- `api/` — OpenAPI specification (`openapi_v1.json` explicitly kept)
- `architecture/` — Current platform, Face, VPAS PART specs (excluding archived subtrees)
- `compliance/` — Compliance and privacy packs
- `devex/` — Developer experience golden paths
- `engineering/` — Onboarding, packaging, PR learning registry (`.md` only; generated JSON/HTML excluded)
- `enterprise/` — Deployment and integration guides (excluding sales/benchmarks)
- `integrations/` — Integration golden paths
- `onboarding/` — Onboarding golden path
- `operations/` — Runbooks (DR, incident, scaling, SLA)
- `plugins/` — Plugin documentation
- `processes/` — Engineering process documentation
- `rules/` — Scanner rule catalogue
- `standards/` — Architecture, engineering, intelligence, operations, trust standards
- Active root guides: `getting-started.md`, `index.md`, `architecture.md`, `enterprise.md`, `VENRUK_COMPLETE_PRODUCT_GUIDE.md`, `gdpr.md`, `dpdp.md`, `slo.md`

---

## Restoring archived content

To restore a folder to the active tree:

```bash
git mv docs/archive/<path> docs/<path>
```

Update `.cursorignore` and this README if the restored content should be re-indexed.

---

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Broken relative links from active docs → archived paths | Search `docs/` for links to archived paths; update to `docs/archive/...` if references must remain |
| CI scripts referencing `docs/platform_qualification/` | Point scripts at `docs/archive/platform_qualification/` or symlink if needed |
| `@docs` no longer surfaces PQP/vision context | Intentional — use explicit path `docs/archive/...` when historical context is needed |
| `engineering/pr_issue_learning_dataset.json` excluded from AI | File remains on disk; workspace rule still applies; agents can read via explicit path |
