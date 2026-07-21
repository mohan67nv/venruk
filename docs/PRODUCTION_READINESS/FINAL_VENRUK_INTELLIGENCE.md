# FINAL — Venruk Intelligence Integration Plan (2031 Horizon, GA-Safe)

Version: 1.1  
Status: **APPROVED** — founder + Claude Fable (2026-07-21); planning only; P-05 Wave 3 untouched  
Date: 2026-07-20 (updated 2026-07-21)  
Branch verified: `dev` @ `a96e25f`  
Authority: [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md) · [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md)  
Input: [VENRUK_MASTER_PROMPT_FINAL.md](./VENRUK_MASTER_PROMPT_FINAL.md) · [CURSOR_COMPOSER_BUILD_HANDOFF_REPORT.md](./CURSOR_COMPOSER_BUILD_HANDOFF_REPORT.md)

**Positioning guardrail (mandate at GA):** Venruk ships **visibly differentiated** — not an AI PR reviewer with extras. The governed loop (scan → understand → fix-with-proof → document → learn), the provenance passport, and the **≤3-comment signal** are the brand. The PR bot is the **front door**, never the house. Agents and MCP are **surfaces and loops on VPAS**, not a separate “agent platform” product.

---

## 1. Report corrections (Phase 0.2)

The handoff report was directionally correct on sprint progress but **optimistic on product depth**. Verified against the tree:

| Handoff claim | Actual state | Evidence |
|---------------|--------------|----------|
| PC-03 Fix Agent “✅ Complete” | **Partial** — propose/approve/record exist; validation stubbed; apply triggers re-scan, not patch write | `product/registry.py` L56 `status="partial"`; `product/fix_agent/facade.py`; `fixes/autonomous.py` placeholder remediate |
| “Fix with proof (PV-02)” shipped via Fix Agent | **Partial** — real 4-level validation lives in **PC-06 execution**, not PC-03 | `intelligence/fix_validation.py`; `product/execution/validation.py`; `ExecutionValidationPanel.tsx` |
| MCP “planned / partial backend” | **Built** — 12-tool stdio MCP server + IDE bridges; gap is tier gating + 3 named tools, not existence | `integrations/mcp_server.py`; `cli/commands/mcp.py`; ENG-0408 `implemented` |
| Copilot only under `product/copilot` | **Two-layer** — Gen4 kernel `copilot/` + PC-04 facade `product/copilot/facade.py` | `copilot/kernel.py`; `product/copilot/facade.py` |
| ImportGraph “not wired to dashboard” | **Fixed in P-05 Wave 2** — was true at handoff authoring time for older commits | `diagram_generator.py`; `batch_b.py`; `DependencyGraphCanvas.tsx` |
| Entitlements “WIP uncommitted only” | **Partial** — `platform/entitlements.py` + manifest exist in tree; not all surfaces enforce (MCP, copilot kernel) | `platform/entitlements.py`; `platform/tier_gate.py` |
| PC-08 learning “backend only, partial” | **Understated** — L1–L6 pipeline with JSONL stores, outcome ingestion, pattern/wisdom layers is substantial backend; **no UI** | `product/learning/store.py`; `outcome_runtime.py` |
| GitHub App “partial backend” | **Stub composition** — handler publishes reviews but docstring states **“No scanner calls”**; PR-01 needs delta scan + Check wiring | `integrations/github_app/handler.py` L36 |
| Passport “partial” with publish path | **Backend built; crypto/attribution absent** — compositional artifact only | `product/knowledge/models.py` L354–440; `passport.py` |
| Readiness “~86%” | **Target metric**, not measured gate — honest for P-05 Wave 2 *plan*; integration E2E for org/knowledge incomplete until K-17 | `01_LIVE_EXECUTION_STATUS.md` |
| All product programs default ON | **True** via feature flags; registry marks **every PC as `partial`** | `product/feature_flags.py`; `product/registry.py` |

**Net:** The handoff report is reliable for **sprint ledger (P-00→P-05 W2)** and **architecture layering**. It overstates **PC-03 maturity**, understates **MCP + PC-06 execution**, and treats **2031 capabilities as nearer than the code supports**.

---

## 2. Phase 0 — Verified module reality

Eight modules inspected with file-level verification (not rubber-stamped).

### 2.1 Intelligence store (`store/` + `intelligence/`)

| Aspect | State | Paths |
|--------|-------|-------|
| Scan persistence | **Built** | `store/_filesystem.py`, `store/_models.py` — manifests + artifacts, integrity hash |
| Unified event store | **Absent** | Fragmented JSONL: audit, memory, learning, CVE alerts, fleet stats |
| Append-only logs | **Partial** | `engineering_memory.jsonl`, `cve_alerts.jsonl`, `PersistentSemanticGraph` (append-only nodes/edges) |
| Outcome/feedback | **Partial** | `fleet_pattern_aggregator.py` (`fixed`/`false_positive`/`accepted_risk` counters); not PR defer/ignore stream |
| Risk ledger | **Absent** | No per-path event-sourced risk; `risk_attribution_models.py` is computed heuristics only |
| Audit trail | **Built** | `trust/audit.py` — append-only JSONL; `scan.created`, workspace access types |

### 2.2 Fix agent loop (`product/fix_agent/` + `product/execution/`)

| Loop step | PC-03 Fix Agent | PC-06 Execution |
|-----------|-----------------|-----------------|
| Propose | Partial (plan + stub remediate) | Built (`generate_patches`) |
| Validate | **Absent** on facade | Built (`FixValidationPipeline` via `ExecutionValidationRuntime`) |
| Apply | Partial (governance gate + `scan.run` audit, no file write) | Built (`GitRuntime`, opt-in auto-apply flag **default OFF**) |
| Record | Built (`remediations.jsonl`) | Built (`execution_events.jsonl`, `execution.outcome.recorded` → PC-08) |

**Autonomy controls (built):** human approval required, `ReasoningGovernance`, confidence policy (`confidence.py`), `product.execution.auto_apply` default OFF, max 3 remediation attempts (`fixes/autonomous.py`).

### 2.3 Passport & blueprint (PC-07 / M028)

| Aspect | State | Paths |
|--------|-------|-------|
| Passport assembly | **Built** | `product/knowledge/passport.py`, `models.py` `EngineeringPassport` |
| Blueprint engine | **Built** | `product/knowledge/blueprint_engine.py` |
| API | **Built** | `GET /v1/api/product/knowledge/passport` (`knowledge_routes.py`) |
| M028 dedicated UI | **Absent** | Planned Wave 3 K-14; knowledge panel summary only |
| `content_hash` on passport | **Absent** | Hash exists on `KnowledgeObject`, `PublicationManifest` — not on passport body |
| Signing / AI attribution | **Absent** | No signature fields; `model_identity` on augmentation layer only |

### 2.4 MCP module

| Aspect | State | Paths |
|--------|-------|-------|
| Server | **Built** — stdio JSON-RPC | `integrations/mcp_server.py` `run_stdio_server()` |
| Tools | **12 built** | health, latest_scan, fleet_health, workspace, persona, scan_report, workspace_view (10 kinds), search, explain, impact, reachability, policy_evaluate |
| Client bridges | **Built** | `ide_integration.py`, `jetbrains/mcp_bridge.py` |
| Copilot tool bridge | **Partial** — 4/12 tools | `copilot/tools/registry.py`, `copilot/planner/planner.py` |
| Tier gating | **Absent** at MCP layer | Entitlements exist elsewhere; MCP invokes ungated |
| Missing vs M1 prompt names | **Partial** | No `get_passport`, `get_dependency_graph`, `query_intent` tools (partially covered by workspace_view / search) |

### 2.5 Copilot (PC-04)

| Aspect | State | Paths |
|--------|-------|-------|
| Kernel + planner | **Built** | `copilot/kernel.py`, `copilot/planner/planner.py` |
| Product facade | **Built** | `product/copilot/facade.py` |
| Model routing | **Built** | `copilot/providers/router.py` — deepseek → anthropic → openai → local → mock |
| Capabilities | **Built** — 10 | `copilot/capabilities/registry.py` |
| Dashboard `/copilot` page | **Absent** | Wave 3 K-12; API routes exist |
| Tier quota at kernel | **Partial** | `ai_ask_monthly` in tiering spec; not enforced inside kernel |

### 2.6 Decision Queue

| Aspect | State | Paths |
|--------|-------|-------|
| ROI ranking | **Built** | `reasoning/decision_intelligence.py`, `comparative_decision.py` |
| Widget projection | **Built** — top 5 + comparative | `projections/widgets/batch_a/engineering.py`, `DecisionQueueWidget.tsx` |
| Per-PR cap | **Partial** — hardcoded 3/5/8 slices | `projections/builder.py` L245; `scan_report/v1.py` EXECUTIVE_MAX_DECISIONS=3 |
| `noise_budget` config | **Absent** | Strategic doc only |
| Memory enrichment in queue | **Partial** — API exists, not wired to DTO | `intelligence/memory_store.py`; not in DecisionQueue projection |

### 2.7 Scanners L1/L2 vs model-backed

| Layer | Reality | Paths |
|-------|---------|-------|
| L1 deterministic | **Built** — Semgrep, Trivy, Gitleaks, native rules, import graph, config/docker/k8s/tf scanners | `scanners/` |
| L2 graph/reasoning | **Built** — ImportGraph, KnowledgeGraph, reachability, correlation | `scanners/architecture/import_graph.py`, `intelligence/graph.py`, `reachability_analyzer.py` |
| L3 model-backed | **Partial** — copilot, fix generation, review (`ai/reviewer.py` exists); not unified PR agent | `copilot/`, `intelligence/fixer.py`, `workflow/` |
| ImportGraph consumers beyond G-25 | **Partial** — architecture scanner, knowledge_objects, diagram_generator; not EKPP flow blueprints or PR agent yet | grep: 4 primary code paths |

### 2.8 Learning (PC-08)

| Aspect | State | Paths |
|--------|-------|-------|
| Outcome ingestion | **Built** | `product/learning/outcome_runtime.py` ← `execution.outcome.recorded` |
| Stores | **Built** — JSONL append | `outcome_records.jsonl`, `learning_events.jsonl`, patterns, verdicts, wisdom |
| Feedback signals | **Built** | `final_outcome`, confidence predicted/actual, recommendation validation mapping |
| PR accept/ignore/defer → learning | **Partial** — execution outcomes wired; no GitHub PR feedback loop until PR-01 |
| UI | **Absent** | Backend only |

---

## 3. Verified capability map (Phase 1)

Strategy names retained for planning continuity. Verdict: **Confirm** / **Correct** / **Reject**.

| # | Strategy capability | Verdict | Correct home in Venruk | Repo evidence | Delta (honest) |
|---|---------------------|---------|------------------------|---------------|----------------|
| **A1** | Continuous Risk Ledger | **Correct** | Intelligence store fragments + PC-08 outcomes + scan history UI (K-06) | No risk ledger; `fleet_pattern_aggregator.py`; `learning/store.py` | Append-only **risk_event** type; decay; incident→path weight — **not started** |
| **A2** | Agent Provenance Chain | **Correct** | `trust/audit.py` + execution/remediation JSONL + fix job records — **not** snapshot blobs | `AuditEvent.actor` string only; `execution_events.jsonl`; no model_id | Attribution schema on audit + execution events; hash chain **post-GA crypto** |
| **A3** | Remediation Trust Ladder | **Confirm** | PC-06 execution confidence + PC-03 approval + PR-04/PR-05 | `product/execution/confidence.py`; `FixPlan.requires_human_approval`; governance gates | Per-rule graduation **table** absent; trust stages not persisted |
| **A4** | Fleet Immune System | **Correct** | `fleet_pattern_aggregator.py` + PV-01 fleet PR + org workspace | Outcome counters by rule_id; fleet BFF + org UI P-05 W1 | **Vaccine** schema + propagation job absent |
| **A5** | 4-layer pipeline + noise budget | **Correct** | L1/L2 scanners → L3 execution/fix → L4 PC-08 learning; Decision Queue caps | Scanners built; validation in execution; caps hardcoded 3/5/8 | Layer contract **doc** absent; unified `noise_budget` + PR-02 config absent |
| **B1** | Counterfactual Replay | **Confirm** (absent) | None — post-GA | No incident replay module | Incident capture **format** only in Bucket 2 |
| **B2** | Intent Ledger | **Correct** | PC-07 knowledge objects + EKPP; adjacency DPO-04 drift | `knowledge_objects.py`; no ticket→code graph | Intent-node optional fields; tracker ingestion post-GA |
| **B3** | Pre-Mortem Forecasts | **Confirm** (absent) | DPO-05 plan generator adjacency; consumes A1 | Not in code | Post-GA after A1 history |
| **B4** | Autonomy Credit Score | **Confirm** (absent) | Requires A2 + PV-03 | Not in code | Post-GA; needs GA-day-one attribution capture |
| **B5** | Herd Immunity Network | **Confirm** (absent) | Requires A4 vaccine + legal framework | Not in code | Post-GA; anonymization boundary in schema now |
| **B6** | Provenance Passport | **Correct** | PC-07 `EngineeringPassport` + M028 + PV-04 + P-08 compliance | Passport **built** without crypto/attribution; M028 UI absent | Schema extension — **highest leverage Bucket 2 item** |
| **C1** | Fleet Orchestration Governance | **Correct** | `platform/entitlements.py`, `tier_gate.py` (partial) | Tier domains exist; no agent registry/kill switch | Post-GA after B4 |
| **C2** | Self-Healing Runtime Loop | **Correct** | P-07 observability foundation | Metrics/tracing planned P-07; no telemetry→fix loop | Post-GA; OTel note in P-07 |
| **C3** | Engineering Economics Engine | **Correct** | Reports K-05 + `TECH_DEBT_DASHBOARD` + executive artifacts | Reports backend; debt dashboard docs/json | Post-GA query layer over A1 |
| **C4** | Regulatory Compliance Compiler | **Correct** | P-08 compliance face mode + `governance/ci_policy.py` | Compliance **mode route** in UI spec; policy eval in MCP + governance | Policy-pack **format** v1 in P-08 — not full EU AI Act compiler |
| **C5** | Organizational Twin | **Confirm** (absent) | Query layer post-GA | Not in code | Post-GA simulation over stores |
| **C6** | Semantic Contract Layer | **Correct** | DPO-04 `venruk drift check` + import law + knowledge objects — **not** knowledge objects alone | `governance/ci_policy.py`; import graph; DPO-04 planned | Contract format sketch; post-GA enforcement |
| **M1** | MCP server mode | **Correct** — **closer than prompt assumed** | ENG-0408 `integrations/mcp_server.py` | 12 tools + stdio server **built** | Tier gate + 3 tools + SaaS HTTP transport; **not** greenfield |
| **M2** | Agent governance dogfooding | **Correct** | PC-03 + PC-06 fix loops | Human approval + flags built; no per-job agent attribution | Job-level actor_type/model_id/bounds on execution events |

**Score:** 8 Confirm · 11 Correct · 0 Reject (0 absent items correctly confirmed as absent)

**Overlap with prior “unheard” recommendations:** Claude’s A1–C6 map **is the same strategic set** reframed with IDs. Unique Venruk framing should emphasize **governed loops + provenance passport + fleet learning** — not repackage Greptile as “our agent.” Merge B2+C6+DPO-04 under **“Intent & drift”** post-GA track to avoid three overlapping products.

---

## 4. Three-bucket classification

### Bucket 1 — ALIGNED (GA plan already covers; no new scope)

| ID | GA delivery | Satisfies strategic intent? |
|----|-------------|------------------------------|
| **A3** | PR-04, PV-02, P-04 execution, P-08 PR policy | **Partial** — ladder concept yes; per-rule graduation table no |
| **A5** (L1–L3) | P-03 scanners, P-04 execution validate, PR-03 sandbox, PR-02 review agent | **Partial** — layers exist; contract doc + noise budget no |
| **A4** (v0) | PV-01 fleet PR comments, org/fleet UI, `fleet_pattern_aggregator` | **Partial** — counters yes; immune propagation no |
| **A1** (partial) | PV-03 PC-08 outcome learning, K-06 scan history | **Partial** — outcomes yes; continuous risk ledger no |
| **B6** (v0) | PC-07 passport, PV-04 triggers, P-08 compliance mode shell | **Partial** — compositional passport yes; provenance no |
| **M2** (policy) | Fix agent + execution approval gates, Y36 never auto-merge | **Yes** for governance policy; **no** for attribution chain |

### Bucket 2 — SCHEMA-NOW, BUILD-LATER (P-06 → P-08) — **APPROVED**

Near-zero feature cost — **fields, schemas, config keys, design notes only**. Total honest estimate: **~42–54 engineering hours** across three sprints (fits inside hardening workstreams).

**Founder directive (2026-07-21):** Budget is **not** a constraint. Do **not** minimize schemas to save hours. Design each field set **complete and forward-compatible** so post-GA moat features (B6 crypto/verify, A4 propagation, B1 replay, B4 scoring) need **no schema rework**. Backward-compatible optional fields, but rich enough to be the **permanent shape**.

**Canonical field shapes:** [INTEL_B2_SCHEMA_SPEC.md](./INTEL_B2_SCHEMA_SPEC.md)  
**Sprint scope notes:** [P-06/](./P-06/) · [P-07/](./P-07/) · [P-08/](./P-08/)

| # | Change | Sprint | Module / file | Est. hours | Unlocks |
|---|--------|--------|---------------|------------|---------|
| B2-1 | **Attribution fields** on `AuditEvent.metadata` + execution event payloads: `actor_type`, `model_id`, `task_ref`, `agent_run_id` (optional, backward compatible) | **P-06** | `trust/audit.py`; `product/execution/session.py`; `fixes/autonomous.py` | 8–10h | A2, B4, B6, M2 |
| B2-2 | **Outcome-event extension** — add optional `risk_delta`, `incident_ref`, `paths[]` to `OutcomeRecord.learning_metadata`; document append semantics (keep existing dedupe read) | **P-06** | `product/learning/models.py`; `product/learning/store.py` | 6–8h | A1, B1, B3, PV-03, C3 |
| B2-3 | **Passport schema v2 fields** (optional): `provenance`, `policy_evidence[]`, `content_hash`, `attribution` — no signing implementation | **P-08** | `product/knowledge/models.py` `EngineeringPassport`; `passport.py` populate stubs from snapshot | 4–6h | B6, C4, PV-04 |
| B2-4 | **Vaccine schema stub** in fleet aggregator JSON: `{signature, template_id, confidence, source_repo, anonymization_class}` — no propagation job | **P-08** | `intelligence/fleet_pattern_aggregator.py` | 4–5h | A4, B5 |
| B2-5 | **Policy-pack format v1** JSON schema + loader stub (SOC2/EU-AI-Act **slots**, not full compiler) | **P-08** | `governance/ci_policy.py` or new `governance/policy_packs/` | 6–8h | C4, P-08 compliance mode |
| B2-6 | **Per-PR noise budget** config key in `.venruk.yml` + `review_agent.max_comments` default 3 — wire to PR projection slice only (not full PR-02) | **P-08** | `core/config.py`; `projections/builder.py` PR view | 6–8h | A5, G-23, PR-02 |
| B2-7 | **OTel ingestion interface note** + empty `TelemetryIngestPort` protocol in P-07 design | **P-07** | `docs/PRODUCTION_READINESS/P-07/` + `platform/observability.py` stub | 3h doc + 4h stub | C2 |
| B2-8 | **Intent ref optional field** on knowledge objects + outcomes: `intent_id`, `external_ref` (issue URL) | **P-06** | `product/knowledge/knowledge_objects.py`; `learning/models.py` | 4h | B2, C6, DPO-04 |
| B2-9 | **MCP tier gate hook** — check entitlements before `invoke_tool`; no new tools | **P-08** | `integrations/mcp_server.py` | 4h | M1 partial |

**Rejected from Bucket 2 (GA timeline risk):**

| Item | Reason |
|------|--------|
| Tamper-evident hash **chain** implementation | 20h+ crypto/verification — post-GA B6 full build |
| Unified intelligence event bus | VPAS-hostile refactor — conflicts frozen architecture |
| Full MCP tool suite rename (`get_passport`, etc.) | API churn — add aliases post-GA; workspace_view covers most |
| HTTP/SaaS MCP server | New transport + auth — post-GA M1 (Bucket 3) |

### Bucket 3 — POST-GA ROADMAP

| ID | Generation | Depends on |
|----|------------|------------|
| B1 Counterfactual replay | Gen-1 post-GA | B2-2 incident_ref schema |
| B3 Pre-mortem forecasts | Gen-1 | A1 risk history |
| B4 Autonomy credit score | Gen-2 | B2-1 attribution + PV-03 outcomes |
| B5 Herd immunity network | Gen-3 | B2-4 vaccine + legal |
| C1 Fleet agent orchestration | Gen-3 | B4 |
| C2 Self-healing runtime | Gen-2 | P-07 OTel + PR-03 sandbox |
| C3 Engineering economics engine | Gen-2 | A1 + reports |
| C5 Organizational twin | Gen-3 | A1 + B2 + B4 + C3 |
| C6 Semantic contracts (enforce) | Gen-2 | DPO-04 + B2-8 |
| M1 MCP product (HTTP, docs, full tool parity) | **Gen-1 post-GA ship #2** | B2-9 tier gate |
| B6 Provenance passport (signing, verify UI) | **Gen-1 post-GA ship #1** | B2-3 schema |
| DPO-01…DPO-11 | Parallel post-GA track | G-26 |

**Recommended first post-GA ship:** **B6 Provenance Passport upgrade** (demoable to enterprise/regulated buyers; compounds PV-04; Bucket 2 schema makes it a **weeks not quarters** build). **Second:** **M1 MCP productization** (distribution moat — Venruk as governed brain in every IDE).

**Not recommended first post-GA ship:** B5 herd immunity (legal/privacy): C5 org twin (needs data volume): generic multi-agent orchestration platform.

---

## 5. Bucket 2 change-list — folded into sprint scope notes

| Sprint | Scope doc | INTEL items |
|--------|-----------|-------------|
| P-06 | [P-06/README.md](./P-06/README.md) | B2-1, B2-2, B2-8 + entitlements wiring start |
| P-07 | [P-07/README.md](./P-07/README.md) | B2-7 |
| P-08 | [P-08/README.md](./P-08/README.md) | B2-3, B2-4, B2-5, B2-6, B2-9 + entitlements complete |

**P-08 conflict — resolved:** Bucket 2 stays **subordinate to PR-01 GitHub App GA**. Parallel schema+docs only — **no** MCP HTTP server or passport verify UI at GA.

**Drop order if PR-01 slips:**

| Order | Item | Action |
|-------|------|--------|
| **Never drop** | B2-3 passport fields, B2-6 noise budget, B2-9 tier gates | Brand-defining |
| **Drop 1st** | B2-5 policy packs | Defer loader |
| **Drop 2nd** | B2-4 vaccine stub | Defer schema file |

---

## 6. Post-GA generation roadmap (dependency graph)

```mermaid
flowchart TB
    subgraph GA["GA @ P-10 — Bucket 1 + 2 schemas"]
        B21[B2-1 Attribution fields]
        B22[B2-2 Outcome extensions]
        B23[B2-3 Passport schema v2]
        PR01[PR-01 GitHub App GA]
        PV03[PV-03 Learning loop]
    end

    subgraph Gen1["Post-GA Gen-1 (~Q1 after GA)"]
        B6[B6 Provenance Passport full]
        M1[M1 MCP product HTTP + docs]
        DPO[DPO-01…05 greenfield wedge]
    end

    subgraph Gen2["Post-GA Gen-2"]
        A1[A1 Risk Ledger build]
        C2[C2 Self-healing loop]
        C3[C3 Engineering economics]
        C6[C6 Semantic contracts enforce]
    end

    subgraph Gen3["Post-GA Gen-3"]
        B4[B4 Autonomy credit]
        C1[C1 Fleet agent governance]
        B5[B5 Herd immunity]
        C5[C5 Org twin]
    end

    B21 --> B6
    B23 --> B6
    B21 --> B4
    B22 --> A1
    PR01 --> PV03
    PV03 --> A1
    A1 --> C3
    A1 --> C5
    B4 --> C1
    B23 --> M1
    P07[P-07 OTel] --> C2
```

---

## 7. Agent & MCP position paper (Phase 3)

### 7.1 Current agentic reality

| Loop | Location | L3 contract (propose → sandbox → validate → confirm → surface) |
|------|----------|----------------------------------------------------------------|
| **Fix Agent PC-03** | `product/fix_agent/facade.py` | Propose ✅ · Sandbox ❌ · Validate ❌ · Confirm ✅ (approve) · Surface ✅ (remediation store) |
| **Execution PC-06** | `product/execution/facade.py` | Propose ✅ · Sandbox partial (git apply staging) · Validate ✅ (`FixValidationPipeline`, L4 regression mock) · Confirm ✅ · Surface ✅ (validation panel + SSE) |
| **Copilot PC-04** | `copilot/kernel.py` | Read/analyze only — **not** an action loop; correct for advisory role |
| **Review agent PR-02** | `workflow/`, `ai/reviewer.py` | **Not productized** — PR-01 handler publishes reviews without delta scan |
| **Autonomous engine** | `autonomous/engine.py` | Separate Gen5 path; not GA customer surface |

**Gaps PR-03/PR-04 close:** PR sandbox test on PR head (PR-03); fix suggestion + validation block in GitHub comment (PR-04); connects PC-06 validation to GitHub surface. **PC-03 should not be marketed as the fix loop** — PC-06 + execution workspace is the honest L3 path today.

### 7.2 MCP assessment

**Today:** `venruk mcp serve` exposes 12 read tools over stdio. Copilot uses 4 via `ToolRegistry.with_mcp_defaults()`. **No tier gating. No write tools.** Partial overlap with M1 wishlist:

| M1 tool (prompt) | Today |
|------------------|-------|
| `get_risk_profile` | Partial — `venruk_reachability` + workspace risk sections |
| `get_findings` | Via `venruk_search` category findings |
| `get_dependency_graph` | **Gap** — add alias to `DiagramGenerator` / repository view (post-GA, ~6h) |
| `get_passport` | **Gap** — add tool wrapping `KnowledgePublishingService.passport()` (~4h) |
| `query_intent` | **Absent** — needs B2-8 intent schema first |

**Security posture for v1 product:** read-only, tier-gated via B2-9, project_root scoped, no write/fix/apply tools. Write tools would duplicate PC-06 without governance UI — **Do not build.**

### 7.3 Recommendation (no hedge)

| Decision | Bucket | Timing | Est. |
|----------|--------|--------|------|
| MCP tier gate + entitlement check | **Bucket 2** | **P-08** alongside GitHub App | 4h |
| MCP alias tools (passport, dependency graph) | **Bucket 3** | First post-GA M1 sprint | 10h |
| HTTP/SaaS MCP + marketplace docs | **Bucket 3** | Post-GA M1 | 40–60h |
| Full agent platform / orchestration UI | **Do not build** | — | — |

**Venruk is not an “agent company.”** Agents are **governed subroutines** of VPAS. MCP is **distribution**, not the product.

---

## 8. Commercial mapping

**Standing rule (from tiering spec):** Intelligence is **never metered per review**. Tiers gate **depth, fleet size, and governance** — not individual scanner findings.

| Capability cluster | Free | Pro | Enterprise | Notes |
|--------------------|------|-----|------------|-------|
| Scanners L1/L2 | ✅ full suite | ✅ | ✅ | Never meter findings |
| GitHub App PR bot (PR-01) | ✅ basic | ✅ | ✅ + org policies | Acquisition wedge |
| Fix Agent PC-03 | show patches; manual apply | apply + create-pr | fleet policies | PC-06 execution Pro+ |
| Venruk AI / Copilot | 150 asks/mo | 1000/mo | unlimited | Not per-review |
| Execution + validation proof | trial only | ✅ | ✅ + audit export | PV-02 surface |
| Knowledge passport/blueprint | ❌ | ✅ publish | ✅ + provenance B6 | M028 UI Wave 3 |
| Architecture graph G-25 | ❌ / trial | ✅ single repo | ✅ fleet context PV-01 | |
| MCP server | ❌ | ✅ read-only | ✅ + policy_eval | B2-9 gate |
| Org learning PC-08 | repo-scoped | cross-repo account | fleet patterns A4 | |
| Provenance passport B6 | ❌ | summary hash | full verify + compliance C4 | Post-GA full |
| Agent autonomy / fleet orchestration C1 | ❌ | ❌ | contact gate | Post-GA |
| Noise budget / review strictness PR-05 | default 3 comments | configurable | fleet policy packs | B2-6 config |

---

## 9. Do-not-build list (hard pushback)

| Item | Verdict | Reason |
|------|---------|--------|
| **“Better Greptile” standalone SKU** | **Do not build** | Commodity; violates positioning. PR bot is a **feature**, not the brand |
| **Generic multi-agent orchestration platform** (LangGraph-as-product) | **Do not build** | Clone of Cursor/CrewAI; VPAS already has copilot + fix + execution |
| **Auto-merge / fully autonomous apply at GA** | **Do not build** | Conflicts with approve-gated AI; Y36 contract |
| **Write-capable MCP tools (apply_fix, merge_pr)** | **Do not build at GA** | Bypasses execution governance + audit |
| **Graphify as customer feature** | **Do not build** | Master plan exclusion; dev tool only |
| **SAML / plugin marketplace UI at GA** | **Do not build** | Explicitly deferred |
| **Unified intelligence event bus (VPAS redesign)** | **Do not build** | Frozen architecture; use JSONL schema extensions instead |
| **Herd immunity network (B5) before legal framework** | **Do not build** | Privacy/regulatory trap |
| **Organizational twin (C5) before A1+B2 data** | **Do not build** | Empty simulation |
| **Full EU AI Act compliance compiler at GA** | **Do not build** | Scope explosion; policy-pack v1 (B2-5) sufficient |
| **Self-healing runtime (C2) before P-07 OTel proven** | **Do not build** | No telemetry ingestion |
| **Counterfactual replay engine before incident schema** | **Do not build** | B2-2 first |
| **Duplicate scanner stack for “AI review”** | **Do not build** | Reuse L1/L2 + PR-02 review agent on existing findings |
| **Six separate products for B2/C6/DPO drift** | **Do not build** | Merge under Intent & Architecture Integrity track |
| **2031 adaptive/personalized UI engine** | **Do not build pre-GA** | BUILD_STATUS_GAP_MATRIX 2031 deferral |
| **Tamper-evident hash chain in Bucket 2** | **Defer** | Belongs to B6 post-GA; Bucket 2 optional fields only |

**Clone test:** If a feature could be described as “X but with our logo,” reject unless X is **PR table stakes (PR-01)** or **clearly wrapped in governed loop + proof + learning**.

---

## 10. Founder decisions (2026-07-21) — all 10 resolved

| # | Question | Decision |
|---|----------|----------|
| 1 | PC-03 vs PC-06 story | **Unify now:** market **PC-06 Execution** as the fix loop; PC-03 facade → internal/legacy. Facade merge is **post-GA refactor**, not GA work. |
| 2 | PR-01 vs P-08 load | Accept all Bucket 2 as **parallel schema+docs** in P-08. Drop order: B2-5 first, B2-4 second if PR-01 slips. |
| 3 | Post-GA ship priority | **#1 B6 Provenance Passport** (crypto/verify). **#2 M1 MCP productization**. Confirmed. |
| 4 | EU AI Act | **Readiness-not-full-product** at GA. B2-3 fields make us demo-ready; full compiler only against signed enterprise deal. |
| 5 | Herd immunity (B5) | **Permanently opt-in, enterprise-only**, parked until legal framework. Keep `anonymization_class` in B2-4 at zero cost. |
| 6 | Noise budget | Default **3/PR** is the **permanent brand signature**; configurable at Pro+. “If Venruk comments, it matters.” |
| 7 | Entitlements | **Yes** — wire tier gates at copilot kernel + MCP + GitHub App across P-06/P-08. **No unenforced tiers at GA.** |
| 8 | Intent tracker | **GitHub Issues first** (reuse GitHub App auth), Linear second, Jira with enterprise. |
| 9 | Autonomy credit (B4) | **Separate lanes; agents-only at first.** No human-contributor scoring at launch (EU employee-monitoring/works-council risk). Human scoring only later, opt-in, if ever. |
| 10 | Post-GA first squad | **Platform Velocity** (fleet/portfolio moat), not DPO. Revisit DPO once PV retention data exists. |

**Do-Not-Build list:** accepted in full, no overrides. Keep enforcing the **clone test** on every future proposal.

**Scope discipline:** Implement Bucket 2 within P-06/P-07/P-08 sprints; Bucket 3 remains **architecture-ready planning only** (no implementation); no code outside approved INTEL-B2 items until those sprints start.

---

## Report

```
Report:
  Phase 0 verification: complete (8 modules inspected, 11 corrections to handoff report)
  Capability map: 8 confirmed / 11 corrected / 0 rejected
  Bucket 1: 6 items · Bucket 2: 9 items APPROVED (est. 42–54h; full forward-compatible schemas) · Bucket 3: 12 items planning-only
  Bucket 2 folded · founder decisions recorded · P-06/P-07/P-08 scope notes created
  INTEL_B2_SCHEMA_SPEC.md: canonical permanent field shapes
  GA plan conflicts: P-08 resolved — subordinate to PR-01; drop B2-5 → B2-4; never drop B2-3/B2-6/B2-9
  Positioning mandate: governed loop + passport + 3-comment signal = brand; PR bot = front door
  P-05 Wave 3: untouched
  Code changes: none
  Open questions: 0 (10/10 resolved)
```

---

END
