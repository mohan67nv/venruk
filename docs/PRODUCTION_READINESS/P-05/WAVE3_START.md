# P-05 Wave 3 — started

**Date:** 2026-07-21  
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
| K-14 | Blueprint + passport drill-downs | M027, M028 | ◻ Planned |
| K-15 | Executive / Trends / Benchmarks shells | M005–M006, M018, M029 | ◻ Planned |
| K-16 | Command palette polish | M024 | ◻ Planned |
| K-17 | Playwright E2E | — | ◻ Planned |

---

## K-10 / K-11 notes

- **Onboarding:** four-step wizard (welcome → connect → scan → explore); completion stored in `localStorage` (`venruk.onboarding.v1.completed`); home CTA when incomplete.
- **Notifications:** full-page center reuses `useNotifications` BFF; header drawer links to `/notifications`.
- **Venruk AI (K-12):** user-facing name **Venruk AI** at `/venruk-ai`; mock registry path `/copilot` kept as alias only. Tier-gated via `venruk_ai` entitlement.
- **Finding detail (K-13):** full page at `/findings/detail?id=` (static-export stand-in for `/findings/:id`); drawer links **Full page**; BFF `GET /v1/api/workspace/findings/{id}`.

---

## Verification

```bash
make face-build
uv run pytest tests/integration/devex/test_organization_knowledge_smoke.py -q
```

---

END
