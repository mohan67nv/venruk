# Product Capability Tracker (Live) — Sprint 9

**Status:** Active — non-VPAS product layer (`src/venruk/product/`)
**Last verified:** 2026-07-05 (Phases 9.0–9.2 core)
**Owner:** Cursor + Venruk Product Team
**Canonical detail plan:** `PRODUCT_CAPABILITIES/06_PRODUCT_IMPLEMENTATION_PLAN.md`
**Registry:** `ProductCapabilityRegistry` (separate from ENG-0008)

---

## Rollup snapshot

| Metric | Value |
|--------|-------|
| Product capabilities | 6 (PC-01…PC-05 + DDE) |
| ✅ MVP delivered | **6** (PC-01…PC-05 + DDE) |
| 🟡 Foundation only | **0** |
| ⬜ Pending | **0** |
| Tests | foundation (18) + copilot (6) + fix_agent (8) + enterprise/delight (15) |
| Import law | `test_product_layer_respects_import_law` — PASS |

---

## Per-capability tracker

| Product ID | Capability | Status | Package | Feature Flag | Phase |
|------------|------------|--------|---------|--------------|-------|
| PC-01 | Engineering Identity | 🟡 MVP | `product/identity/` | `product.identity` | 9.1 ✅ |
| PC-02 | Engineering Voice Engine | 🟡 core | `product/voice/` | `product.voice` | 9.2 ✅ |
| PC-03 | AI Fix Agent | 🟡 MVP | `product/fix_agent/` | `product.fix_agent` | 9.4 ✅ |
| PC-04 | Engineering Copilot | 🟡 MVP | `product/copilot/` | `product.copilot` | 9.3 ✅ |
| PC-05 | Enterprise Features | 🟡 MVP | `product/enterprise/` | `product.enterprise` | 9.5 ✅ |
| DDE | Developer Delight Engine | 🟡 MVP | `product/delight/` | `product.delight` | 9.2/9.6 ✅ |

---

## DDE architectural core (delivered)

| Component | Spec § | Module |
|-----------|--------|--------|
| Guardrail pipeline (7 stages, no bypass) | §67 | `product/delight/guardrails.py` |
| Engineering Truth Principle | §66 | evidence-required in `ExperienceRequest` |
| Safety Rules (no secrets, no individual targeting) | §68 | privacy + safety stages |
| LLM Formatter (fact-preserving) | §69 | `product/voice/llm_formatter.py` |
| Enterprise policy toggles | §72 | `disabled_experiences`, `humor_allowed` |

---

## Product routes (v1)

| Route | Capability |
|-------|-----------|
| `GET /v1/api/product/catalog` | Registry |
| `GET /v1/api/product/identity` | PC-01 |
| `GET /v1/api/product/identity/share` | PC-01 |
| `POST /v1/api/product/voice/narrative` | PC-02 |
| `GET /v1/api/product/voice/executive-summary` | PC-02 |
| `POST /v1/api/product/copilot/chat` | PC-04 |
| `GET /v1/api/product/copilot/explain` | PC-04 |
| `GET /v1/api/product/fix/explain` | PC-03 |
| `GET /v1/api/product/fix/recommend` | PC-03 |
| `POST /v1/api/product/fix/apply` | PC-03 |
| `GET /v1/api/product/enterprise/health` | PC-05 |
| `GET /v1/api/product/enterprise/scorecard/{org_id}` | PC-05 |
| `POST /v1/api/product/delight/experience` | DDE |

## Product CLI (`venruk product …`)

`identity` · `story` · `roast` · `compliment` · `wrapped` · `celebrate`
— all feature-flag gated; delight commands enforce the guardrail pipeline.

---

## PC-03 safety gates (delivered)

| Gate | Enforcement |
|------|-------------|
| Governance (ENG-0211) | `apply` returns `forbidden` if `ReasoningGovernance.evaluate` fails |
| Human approval | `apply` returns `awaiting_approval` unless remediation state is `approved` — never auto-merges |
| Audited apply | apply routed through Command Bus (ENG-0712) with audit id |
| Append-only audit | `RemediationStore.get` returns latest state transition (bug fixed in 9.4) |

---

**Status:** Sprint 9 complete — all 6 product capabilities (PC-01…PC-05 + DDE)
delivered at MVP level on the non-VPAS product layer. **Next:** Sprint 10+ (Gen6+).
