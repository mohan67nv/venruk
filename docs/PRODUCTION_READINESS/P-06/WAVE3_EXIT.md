# P-06 Wave 3 — Billing + entitlements — EXIT

**Status:** **COMPLETE**  
**Closed:** 2026-07-21  
**Start:** [WAVE3_START.md](./WAVE3_START.md)  
**Wave 4 start:** [WAVE4_START.md](./WAVE4_START.md)

---

## Exit checklist

| ID | Deliverable | Evidence |
|----|-------------|----------|
| H-09 | Stripe deferred sync | `StripeBillingAdapter.sync_deferred_events()`, `POST /v1/api/account/billing/sync` |
| H-10 | Metered entitlement guard | `MeteredEntitlementGuard` wired in `job_orchestrator._record_billing` |
| H-11 | Copilot tier gate | `copilot/kernel.py` — `venruk_ai` / `ai_ask_monthly` |
| H-12 | Enforcement matrix | `platform/entitlements.py` + unit tests |

---

## Verification (green at exit)

```bash
uv run pytest tests/unit/platform/test_entitlements_enforcement_green.py \
  tests/unit/platform/test_billing_entitlements_wave3_green.py \
  tests/unit/copilot/test_copilot_tier_gate_green.py -q
```

---

END
