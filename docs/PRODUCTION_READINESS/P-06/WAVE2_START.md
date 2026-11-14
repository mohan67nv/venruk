# P-06 Wave 2 — Governance + settings UI — START

**Status:** **IN PROGRESS**  
**Started:** 2026-07-21  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Wave 1 exit:** [WAVE1_EXIT.md](./WAVE1_EXIT.md)

---

## Wave 2 goal

Ship domain-scoped governance (G-03, G-19): policy evaluation with org/repo isolation, suppressions BFF CRUD, and settings UI for M022/M036.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| H-05 | Domain-scoped policy engine + evaluate API | ✅ |
| H-06 | Suppressions BFF CRUD (`/v1/api/governance/suppressions`) | ✅ |
| H-07 | Policy rules editor (`/settings/policies`, M022) | ✅ |
| H-08 | Suppression manager UI (`/settings/suppressions`, M036) | ✅ |

---

## Key paths

| Area | Path |
|------|------|
| Domain policy engine | `src/venruk/governance/domain_policy.py` |
| Suppression store | `src/venruk/governance/suppressions.py` |
| Governance BFF | `src/venruk/dashboard/routes/governance_routes.py` |
| Policy UI (M022) | `web/src/components/settings/PolicyRulesEditorPanel.tsx` |
| Suppression UI (M036) | `web/src/components/settings/SuppressionManagerPanel.tsx` |
| Unit tests | `tests/unit/governance/test_domain_policy_green.py` |
| Integration smoke | `tests/integration/devex/test_governance_wave2_smoke.py` |

---

## Verification

```bash
uv run pytest tests/unit/governance/test_domain_policy_green.py tests/unit/governance/test_suppressions_green.py -q
uv run pytest tests/integration/devex/test_governance_wave2_smoke.py -q
make lint-gate format-check-gate
make face-build
```

**Wave 2 exit gate:** Policy org/repo isolation tests green; suppressions API + UI smoke green.

---

END
