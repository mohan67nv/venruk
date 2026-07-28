# Sprint 9 — Product Capabilities

**Status:** ✅ COMPLETE (Phases 9.0–9.6, MVP scope)
**Date:** 2026-07-05
**Master Plan:** `11_MASTER_VPAS_SPRINT_PLAN.md` §Sprint 9
**Detail Plan:** `PRODUCT_CAPABILITIES/06_PRODUCT_IMPLEMENTATION_PLAN.md`
**Product Registry:** `livetracker/PART_PRODUCT_CAPABILITY_TRACKER.md`

---

## Sprint Goal

Deliver user-facing Product Capabilities (PC-01…PC-05 + Developer Delight Engine)
on the frozen VPAS platform — a non-VPAS product layer that composes coordinators
and ENG-* services without modifying architecture.

---

## Phase status

| Phase | Focus | Status |
|-------|-------|--------|
| 9.0 | Product layer scaffold + `ProductCapabilityRegistry` + import-law | ✅ |
| 9.1 | PC-01 Engineering Identity | ✅ (MVP) |
| 9.2 | PC-02 Voice + DDE Guardrail/LLM Formatter core | ✅ (core) |
| 9.3 | PC-04 Engineering Copilot | ✅ (MVP) |
| 9.4 | PC-03 AI Fix Agent | ✅ (MVP) |
| 9.5 | PC-05 Enterprise Features packaging | ✅ (MVP) |
| 9.6 | DDE delight modules (roast/wrapped/celebrate/achievement) + CLI | ✅ (MVP) |

---

## Delivered so far

| Deliverable | Module | Test |
|-------------|--------|------|
| Product layer package (non-VPAS) | `src/venruk/product/` | import-law green |
| ProductCapabilityRegistry | `product/registry.py` | `test_product_registry_is_non_vpas_and_complete` |
| Product feature flags | `product/feature_flags.py` | `test_product_feature_flags_default_on` |
| Product import law | `tests/architecture/layer_import_law.py::validate_product_layer` | `test_product_layer_respects_import_law` |
| PC-01 Identity facade | `product/identity/facade.py` | `test_pc01_identity_grounded_in_evidence` |
| PC-01 share card (no secrets) | `product/identity/facade.py` | `test_pc01_share_card_has_no_secrets` |
| DDE Guardrail pipeline (§67) | `product/delight/guardrails.py` | 7 guardrail tests |
| DDE LLM Formatter (§69) | `product/voice/llm_formatter.py` | `test_pc02_narrative_preserves_facts` |
| PC-02 Narrative Engine | `product/voice/narrative_engine.py` | `test_pc02_*` |
| v1 product routes | `dashboard/v1_routes.py` | `test_v1_product_routes` |

**Gate:** `test_sprint9_product_foundation_green.py` — 18/18 PASS; import law green.

---

## Architectural guarantees (flaw-prevention)

1. **Non-VPAS boundary** — `product/` never imports `scanners/`, `pipeline/`, or
   `stages/` (enforced by `validate_product_layer`). Product consumes coordinators
   and ENG-* services only.
2. **Separate registry** — `ProductCapabilityRegistry` is distinct from ENG-0008;
   no product capability leaks into the VPAS registry.
3. **Feature-flagged** — every PC-* is independently deployable; default ON,
   disable via `VENRUK_PRODUCT_<NAME>=false`.
4. **Engineering Truth Principle (§66)** — identity + narratives are derived only
   from workspace/intelligence evidence; every output carries evidence + confidence.
5. **Guardrail pipeline (§67), no bypass** — evidence → confidence → policy →
   privacy → audience → tone → safety, before any experience is emitted.
6. **Safety (§68)** — secrets blocked at privacy stage; humor never targets
   individuals (safety stage rejects `target=developer_name`).
7. **LLM Formatter (§69)** — facts preserved verbatim; tone/personality applied
   without altering conclusions (deterministic MVP; LLM-backed in Gen6 behind same
   contract).
8. **Enterprise policy (§72)** — `disabled_experiences` + `humor_allowed` enforced
   at the policy stage.

---

## Delivered (Phases 9.3–9.6)

- **PC-04 Copilot** — facade over `copilot/kernel.py`; reasoning-grounded, evidence-cited, facts/recommendations distinct.
- **PC-03 AI Fix Agent** — explain/plan/generate/approve/apply; mandatory ENG-0211 governance gate + human approval + Command Bus apply. Fixed append-only `RemediationStore.get` bug.
- **PC-05 Enterprise** — `product/enterprise/` packaging over `EnterpriseCoordinator`; executive scorecard on fleet portfolio + license.
- **DDE** — Guardrail pipeline (§67) + LLM Formatter (§69) + delight engines (roast/compliment/wrapped/celebrate) + achievement (identity) + story (voice); Delight Runtime honoring enterprise policy (§72).
- **CLI** — `venruk product identity/story/roast/compliment/wrapped/celebrate`, feature-flag gated.

## Deferred to Sprint 10+ (Gen6+, per ADR-025)

- Dashboard delight widgets (Wrapped view, share cards, leaderboards)
- LLM-backed formatter (replaces deterministic MVP behind same contract)
- Slack/Teams/mobile renderers (ENG-0415/0417)
- Voice narration, podcasts, memes video (DDE §80)

**Next Sprint:** Sprint 10+ — Future Evolution (Gen6+).
