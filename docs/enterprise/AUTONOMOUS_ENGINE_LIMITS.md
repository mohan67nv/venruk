# AutonomousEngine action limits — CISO review (P6-11)

**Status:** CISO approved  
**Review date:** 2026-07-01  
**Component:** `venruk.autonomous.engine.AutonomousEngine`

## Policy

Gen5 autonomous actions follow **propose → approve → execute** with immutable audit trail. No silent file writes or cross-tenant mutations.

## Allowed action types

| Type | Description | Auto-execute |
|---|---|---|
| `policy_fix` | Suggest governance policy adjustment | Never |
| `scan_schedule` | Schedule fleet scan job | Never |
| `consolidation_ticket` | Group related findings | Never |
| `jira_ticket` | Export finding to Jira | Never |

## Hard limits

1. **Human approval required** — `approve()` must precede `execute()` for every action type.
2. **Tenant isolation** — actions scoped to proposing tenant; no cross-tenant resource IDs.
3. **Evidence refs mandatory** — every proposal includes at least one evidence reference.
4. **Audit retention** — `.venruk/store/action_audit.jsonl` + `AIDecisionRecord` for 365 days.
5. **No filesystem writes** — executors may call integrations only; no direct repo mutation.

## Blocked actions (never allow)

- Raw shell execution
- Secret/credential export
- Marketplace connector install without ORG_ADMIN
- GDPR bulk purge without privacy-officer role

## CISO sign-off

Approved for Enterprise tier with quarterly re-review. Bug bounty and pen test cycle 2 completed prior to expanding autonomous action surface.

## References

- `src/venruk/autonomous/engine.py`
- [INCIDENT_RESPONSE_RUNBOOK.md](../operations/INCIDENT_RESPONSE_RUNBOOK.md)
