# P-06 Wave 3 — Billing + entitlements — START

**Status:** **IN PROGRESS**  
**Started:** 2026-07-21  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Wave 2 exit:** [WAVE2_EXIT.md](./WAVE2_EXIT.md)

---

## Wave 3 goal

Wire billing seam to entitlements enforcement — Stripe sync when configured, metered job guard, copilot tier gate, enforcement matrix tests.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| H-09 | Stripe sync path (`STRIPE_SECRET_KEY`) | ✅ |
| H-10 | Entitlement middleware on metered jobs | ✅ |
| H-11 | Copilot kernel tier gate (`venruk_ai` / `ai_ask_monthly`) | ✅ |
| H-12 | Enforcement matrix + unit tests | ✅ |

---

## Key paths

| Area | Path |
|------|------|
| Stripe sync | `src/venruk/platform/billing.py` |
| Metered guard | `src/venruk/platform/tier_gate.py` |
| Enforcement matrix | `src/venruk/platform/entitlements.py` |
| Account meters | `src/venruk/platform/account_state.py` |
| Copilot gate | `src/venruk/copilot/kernel.py` |
| Billing sync BFF | `/v1/api/account/billing/sync` |

---

## Verification

```bash
uv run pytest tests/unit/platform/test_entitlements_enforcement_green.py \
  tests/unit/platform/test_billing_entitlements_wave3_green.py \
  tests/unit/copilot/test_copilot_tier_gate_green.py -q
make lint-gate format-check-gate
```

---

END
