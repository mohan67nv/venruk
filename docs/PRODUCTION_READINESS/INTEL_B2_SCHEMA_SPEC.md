# INTEL Bucket 2 — Canonical Schema Spec (GA-safe, post-GA-ready)

**Status:** **APPROVED** by founder + Claude Fable (2026-07-21)  
**Authority:** [FINAL_VENRUK_INTELLIGENCE.md](./FINAL_VENRUK_INTELLIGENCE.md) · [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md)  
**Rule:** All fields **optional** at write time (backward compatible). Shapes are **permanent** — post-GA B6 crypto, A4 propagation, B1 replay, B4 scoring must not require schema rework.

**Scope discipline:** Schema + docs + wiring stubs in P-06/P-07/P-08 only. No Bucket 3 feature builds at GA.

---

## Positioning mandate (GA surfaces)

Venruk ships as **governed engineering intelligence**, not an AI PR reviewer with extras.

| Brand at GA | PR bot role |
|-------------|-------------|
| Scan → understand → **fix-with-proof** → document → learn | **Front door** (PR-01), never the house |
| Provenance passport fields (B2-3) | Acquisition wedge only |
| **≤3 comments/PR** default (B2-6) — “If Venruk comments, it matters” | High-signal, not noisy |

**Market story:** PC-06 **Execution** is the fix loop. PC-03 Fix Agent facade → internal/legacy API (post-GA merge).

---

## INTEL-B2-1 — Attribution envelope (`attribution/1.0`)

**Sprint:** P-06  
**Modules:** `trust/audit.py`, `product/execution/session.py`, `fixes/autonomous.py`, `product/learning/models.py` (optional mirror)

Attach under `AuditEvent.metadata["attribution"]` and execution/remediation event payloads.

```json
{
  "schema": "attribution/1.0",
  "actor_type": "human | agent | system",
  "actor_id": "user:uuid | agent:pc-06-execution | system:venruk",
  "actor_display": "optional human-readable label",
  "model_id": "gpt-4.1 | claude-sonnet-4 | local:ollama:deepseek-r1",
  "model_provider": "openai | anthropic | deepseek | local | mock",
  "task_ref": "execution_session_id | remediation_id | pr_number",
  "agent_run_id": "uuid — primary run identifier",
  "parent_run_id": "uuid | null — chain to prior agent/human step",
  "trigger": "manual | auto_apply | pr_webhook | ci_gate | copilot",
  "policy_verdict_id": "uuid | null — links to governance evaluate",
  "tenant_id": "org slug",
  "repo_id": "repository identifier",
  "recorded_at": "ISO-8601 UTC",
  "extensions": {}
}
```

**Unlocks:** A2 provenance chain, M2 dogfooding, B4 agent-only autonomy credit (post-GA), B6 passport attribution block.

**Tests:** Round-trip serialize on audit emit + execution.outcome.recorded fixture.

---

## INTEL-B2-2 — Outcome learning extensions (`learning_metadata`)

**Sprint:** P-06  
**Modules:** `product/learning/models.py`, `product/learning/store.py`

Extend `OutcomeRecord.learning_metadata` (do not break existing keys):

```json
{
  "risk_delta": {
    "schema": "risk-delta/1.0",
    "severity_shift": "up | down | neutral",
    "score_before": 0.0,
    "score_after": 0.0,
    "paths": ["src/pkg/module.py"],
    "rule_ids": ["CC-SEC-001"]
  },
  "incident_ref": {
    "schema": "incident-ref/1.0",
    "incident_id": "uuid",
    "source": "pagerduty | manual | ci | postmortem",
    "occurred_at": "ISO-8601",
    "severity": "critical | high | medium | low"
  },
  "paths": ["normalized/repo/paths affected"],
  "feedback_channel": "execution | pr | dashboard | ci",
  "attribution_run_id": "cross-ref B2-1 agent_run_id"
}
```

**Append semantics:** Keep append-on-write JSONL; document that analytics consumers may aggregate all rows; `outcome_id` dedupe read unchanged.

**Unlocks:** A1 risk ledger build, B1 counterfactual replay, B3 pre-mortem, PV-03, C3 economics.

---

## INTEL-B2-8 — Intent references

**Sprint:** P-06  
**Modules:** `product/knowledge/knowledge_objects.py`, `product/learning/models.py`

**Tracker priority:** GitHub Issues (P-08 App auth) → Linear → Jira (enterprise).

```json
{
  "intent_id": "venruk:intent:uuid",
  "external_ref": {
    "schema": "external-ref/1.0",
    "system": "github_issues | linear | jira",
    "url": "https://github.com/org/repo/issues/123",
    "key": "PROJ-123",
    "title": "optional cached title",
    "linked_at": "ISO-8601"
  }
}
```

**Unlocks:** B2 intent ledger, C6 semantic contracts, DPO-04 drift (post-GA).

---

## INTEL-B2-7 — Telemetry ingest port (P-07)

**Sprint:** P-07  
**Modules:** `platform/observability.py` (protocol stub), `docs/PRODUCTION_READINESS/P-07/OBSERVABILITY_INTEL_B2.md`

```python
# TelemetryIngestPort — OTel-compatible hook (stub at GA)
# ingest_spans(batch) -> None
# ingest_metrics(batch) -> None
# schema: otlp/1.0 reference only at GA
```

**Unlocks:** C2 self-healing runtime (post-GA).

---

## INTEL-B2-3 — EngineeringPassport v2 provenance block

**Sprint:** P-08 — **NEVER DROP** (brand-defining)  
**Modules:** `product/knowledge/models.py`, `product/knowledge/passport.py`

Optional top-level passport fields (populate stubs from snapshot; no crypto at GA):

```json
{
  "content_hash": "sha256:hex of canonical passport body",
  "attribution": { "...": "attribution/1.0 envelope or summary" },
  "provenance": {
    "schema": "passport-provenance/1.0",
    "generated_by": "venruk/passport-assembler/1.0",
    "source_snapshot_id": "scan id",
    "artifact_refs": ["blueprint:id", "report:id"],
    "agent_runs": ["uuid..."],
    "verification": {
      "status": "unsigned | pending | verified",
      "algorithm": null,
      "signature": null,
      "signed_at": null,
      "signer": null
    }
  },
  "policy_evidence": [
    {
      "schema": "policy-evidence/1.0",
      "policy_pack_id": "soc2-baseline | eu-ai-act-readiness",
      "policy_rule_id": "rule ref",
      "verdict": "pass | fail | warn",
      "evaluated_at": "ISO-8601",
      "evidence_refs": ["finding:id", "audit:event_id"]
    }
  ]
}
```

**EU AI Act stance:** Readiness-not-full-product at GA. B2-3 makes demos credible; full compiler only for signed enterprise deals (post-GA C4).

**Unlocks:** B6 crypto/verify (post-GA ship #1), C4 compliance compiler, PV-04 executive triggers.

---

## INTEL-B2-6 — Noise budget (brand signature)

**Sprint:** P-08 — **NEVER DROP**  
**Modules:** `core/config.py`, `governance/ci_policy.py`, `projections/builder.py`, PR-02 review agent config

**.venruk.yml:**

```yaml
review_agent:
  max_comments: 3          # default — permanent brand signature
  max_comments_per_file: 1
  min_confidence: 0.85
  strictness: balanced       # strict | balanced | lenient
  suppress_style: true
  suppress_docs_only_nitpicks: true
```

**Tiering:** Default 3 for all tiers; **configurable at Pro+**. Enterprise may set fleet policy caps.

**Wire at GA:** PR projection slice + config load + tests. Full PR-02 bot wiring continues in PR-01/PR-02 deliverables.

**Unlocks:** A5 noise budget, G-23 north star, PR-05 policy UX.

---

## INTEL-B2-4 — Fleet vaccine schema stub

**Sprint:** P-08 — **drop second** if PR-01 slips  
**Modules:** `intelligence/fleet_pattern_aggregator.py`

```json
{
  "schema": "fleet-vaccine/1.0",
  "vaccine_id": "uuid",
  "signature": "normalized pattern fingerprint",
  "template_id": "fix-template ref",
  "confidence": 0.0,
  "source_repo": "repo id (org-internal)",
  "source_rule_id": "rule",
  "anonymization_class": "none | org_internal | fleet_anonymized | cross_org_opt_in",
  "created_at": "ISO-8601",
  "expires_at": null,
  "extensions": {}
}
```

**B5 herd immunity:** Permanently opt-in, enterprise-only, parked until legal framework. `anonymization_class` keeps door open at zero cost.

---

## INTEL-B2-5 — Policy pack format v1

**Sprint:** P-08 — **drop first** if PR-01 slips  
**Modules:** `governance/policy_packs/` (new), `governance/ci_policy.py` loader stub

```json
{
  "schema": "policy-pack/1.0",
  "pack_id": "venruk-soc2-readiness-v1",
  "framework": "soc2 | eu_ai_act_readiness | dpdp | custom",
  "version": "1.0.0",
  "rules": [
    {
      "rule_id": "string",
      "severity_gate": "critical | high | medium",
      "scope": "repo | org | fleet",
      "evidence_required": ["scan | audit | passport"],
      "passport_evidence_slot": "policy_evidence[].policy_rule_id"
    }
  ]
}
```

P-08 compliance mode UI consumes pack **slots** — not full regulatory compiler.

---

## INTEL-B2-9 — MCP + entitlements + GitHub App tier gates

**Sprint:** P-08 (MCP hook); P-06 begins entitlement wiring  
**Modules:** `integrations/mcp_server.py`, `copilot/kernel.py`, `integrations/github_app/handler.py`, `platform/tier_gate.py`, `platform/entitlements.py`

**GA commitment:** No unenforced tiers at GA for:

- Copilot kernel (`ai_ask_monthly`, `venruk_ai`)
- MCP `invoke_tool` (read-only tools tier-gated)
- GitHub App PR features (PR-01)

**MCP v1:** Read-only tools only. No write/apply/merge tools.

---

## P-08 drop order (if PR-01 slips)

| Priority | Item | Action |
|----------|------|--------|
| **Protected** | B2-3 passport fields, B2-6 noise budget | Never drop |
| **Protected** | B2-9 MCP tier gate (minimal) | Never drop |
| **Drop 1st** | B2-5 policy packs | Defer loader to post-GA |
| **Drop 2nd** | B2-4 vaccine stub | Defer JSON schema file only |

PR-01 GitHub App GA remains **primary** P-08 deliverable.

---

## Verification (each sprint)

```bash
# P-06
uv run pytest tests/unit/trust/ tests/unit/product/learning/ tests/unit/product/execution/ -q

# P-07
uv run pytest tests/unit/platform/ -q -k observability

# P-08
uv run pytest tests/unit/product/knowledge/ tests/integration/devex/ -q
make check
```

---

END
