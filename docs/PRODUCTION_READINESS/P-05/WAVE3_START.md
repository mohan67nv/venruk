# P-05 Wave 3 — started → **COMPLETE** ✅

**Date:** 2026-07-21  
**Exit:** [WAVE3_EXIT.md](./WAVE3_EXIT.md) · Sprint [SPRINT_EXIT.md](./SPRINT_EXIT.md)  
**Sprint:** P-05 Knowledge Workspace  
**Scope:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md) § Wave 3

---

## Wave 3 deliverables

| ID | Deliverable | Mock | Status |
|----|-------------|------|--------|
| K-10 | Onboarding wizard | M023 | ✅ Started — `/onboarding` |
| K-11 | Notifications center page | M025 | ✅ Started — `/notifications` |
| K-12 | Venruk AI chat | M035 | ✅ Started — `/venruk-ai` |
| K-13 | Finding detail page | M019 | ✅ Started — `/findings/detail?id=` |
| K-14 | Blueprint + passport drill-downs | M027, M028 | ✅ Started — `/knowledge/blueprint/detail?id=`, `/knowledge/passport` |
| K-15 | Executive / Trends / Benchmarks shells | M005–M006, M018, M029 | ✅ Started — hero layouts + Executive Paper theme |
| K-16 | Command palette polish | M024 | ✅ Started — grouped sections + Wave 3 routes |
| K-17 | Playwright E2E | — | ✅ Done — org, knowledge, M004 lenses, Wave 3 |

---

## K-10 / K-11 notes

- **Onboarding:** four-step wizard (welcome → connect → scan → explore); completion stored in `localStorage` (`venruk.onboarding.v1.completed`); home CTA when incomplete.
- **Notifications:** full-page center reuses `useNotifications` BFF; header drawer links to `/notifications`.
- **Venruk AI (K-12):** user-facing name **Venruk AI** at `/venruk-ai`; mock registry path `/copilot` kept as alias only. Tier-gated via `venruk_ai` entitlement.
- **Finding detail (K-13):** full page at `/findings/detail?id=` (static-export stand-in for `/findings/:id`); drawer links **Full page**; BFF `GET /v1/api/workspace/findings/{id}`.
- **Blueprint + passport (K-14):** blueprint viewer at `/knowledge/blueprint/detail?id=` (M027); passport at `/knowledge/passport` with publish/share (M028); BFF `GET /v1/api/product/knowledge/blueprints/{id}` and `GET /v1/api/product/knowledge/passport`; library gallery links into drill-downs.
- **Face mode shells (K-15):** Executive hero (M005) + auto **Executive Paper** theme when `mode=executive&profile=executive` (M006); Trends hero shell (M018); Benchmarks hero shell (M029); BFF `/v1/api/workspace/view/{executive|trends|benchmarks}`.
- **Command palette (K-16):** M024 grouped overlay (Navigate · Face modes · Workspace · Export · Help), Wave 3 jump targets (onboarding, notifications, knowledge, passport, Venruk AI), footer keyboard hints, experience search section.
- **Playwright E2E (K-17):** `e2e/organization-knowledge.spec.ts`, `repository-graph-lenses.spec.ts`, `wave3-day-one.spec.ts`; `make face-e2e` runs full Wave 3 suite against `:8010`.

---

## Verification

```bash
make face-build
uv run pytest tests/integration/devex/test_organization_knowledge_smoke.py -q
```

---

END
