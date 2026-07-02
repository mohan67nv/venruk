# Enterprise AI budget enforcement (P6-15 / P6-E9)

**Default cap:** 500,000 tokens/month per Enterprise tenant  
**Enforcement:** `ModelRouter` via `TenantAIBudgetEnforcer`

## Configuration

```python
from venruk.ai.router import ModelRouter

router = ModelRouter(
    project_root=".",
    tenant_id="tenant-enterprise",
    monthly_token_cap=500_000,
)
```

Or use the factory helper:

```python
from venruk.ai.budget import TenantAIBudgetEnforcer

enforcer = TenantAIBudgetEnforcer.enterprise_default(".", "tenant-enterprise")
status = enforcer.budget_status()
```

## Behavior

- Pre-flight check before each `ModelRouter.invoke()` when cap configured
- Usage sourced from `.venruk/store/ai_usage.jsonl` (current UTC month)
- Raises `AIBudgetExceededError` when cap exceeded — no silent downgrade

## Operations

| Utilization | Action |
|---|---|
| < 70% | Normal |
| 70–90% | Notify tenant admin |
| > 90% | Review cap increase or throttle non-critical tasks |
| 100% | Block premium/specialised tiers until next month or cap bump |

## References

- [FINAL_VENRUK_2031.md](../architecture/05-face(B)/FINAL_VENRUK_2031.md) Part 4
- `src/venruk/ai/budget.py`
