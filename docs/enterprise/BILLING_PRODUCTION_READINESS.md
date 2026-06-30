# Production billing readiness — MP6-3

**Status:** Adapter-ready (Stripe deferred until `STRIPE_SECRET_KEY` configured)  
**Module:** `src/venruk/platform/billing.py`

---

## Metering seam

| Provider | Env | Behavior |
|---|---|---|
| `jsonl` (default) | `VENRUK_BILLING_PROVIDER=jsonl` | Append to `.venruk/store/billing_events.jsonl` |
| `stripe` | `VENRUK_BILLING_PROVIDER=stripe` | Queue meter events; sync when key present |

## Environment contract

```bash
# Required for live Stripe sync
export VENRUK_BILLING_PROVIDER=stripe
export STRIPE_SECRET_KEY=sk_live_...

# Optional override for event log path
export VENRUK_BILLING_EVENTS_PATH=/var/venruk/billing_events.jsonl
```

## Metered job types

- `fleet.scan`
- `fleet.analyze`
- `learning.snapshot`
- `fleet.snapshot`

Events recorded via `resolve_billing_meter().record_job()` from worker queue completion hooks (P6-4/P6-5).

## Verification

```bash
pytest tests/unit/platform/test_gtm_production_readiness_mp6_3.py -v
```

Evidence: `docs/architecture/03-integration/post_phase6/evidence/mp6-3-gtm-scale-out.json`
