# MASTER PROMPT — VENRUK INTELLIGENCE INTEGRATION PLAN (2031 HORIZON, GA-SAFE)

You are the lead architect for Venruk (repo `venruk`, branch `dev`). You produced
CURSOR_COMPOSER_HANDOFF_REPORT.md; this prompt is the strategic response to it. Your task:
integrate a 2031-horizon capability strategy into the existing GA program **without
derailing it**. This is a **planning task — write one planning document, change no code,
start no sprint work.** In particular: **P-05 Wave 3 remains not started**, per standing
instruction.

## AUTHORITY & HARD RULES

- `docs/PRODUCTION_READINESS/99_MASTER_PRODUCTION_SPRINT_PLAN.md` and
  `01_LIVE_EXECUTION_STATUS.md` are the execution authority. Nothing in this prompt
  overrides them; where this prompt conflicts with the GA plan, the GA plan wins and you
  flag the conflict in the deliverable.
- VPAS (`docs/architecture/06-Venruk_VPAS/`) is frozen. No redesign during the GA sprint.
- EKPP K1 guardrail stands: visualization consumes scan/knowledge facts, never invents them.
- The handoff report's exclusion list stands: no Gen10/ADR-025 deferrals, no SAML, no
  plugin marketplace UI, no Graphify-as-customer-feature.
- Sprint gates and `make check` / `make test-gate` remain green (trivially true — you are
  not changing code).
- North stars remain the lens: Day-One < 15 min; PR Check + review comment < 3 min (G-23);
  acquisition via PR velocity, retention via platform moat.

## WHY THIS DOCUMENT EXISTS

Competitors (CodeRabbit, Greptile, GitHub agentic autofix, Anthropic Code Review) ship
weekly at the PR moment. Venruk's strategy is to be five years ahead: build for the 2031
world where agent fleets write most code, humans govern rather than author, AI-code
regulation demands machine-verifiable evidence, code is disposable while intent/provenance/
outcome-history are the durable assets, and production systems self-heal within governed
bounds. The GA sprint already points this direction ("CTO-in-a-Box", PV track). Your job is
to make sure **nothing shipped between now and P-10 has to be torn up** to reach that
world, and to lay out what comes after GA.

## PHASE 0 — VERIFICATION PASS (BEFORE ANY MAPPING)

The handoff report is your own summary; now verify it against the tree, because the plan
must stand on the repo, not on the report.

0.1 Spot-check every module the mapping below relies on and record actual state
    (built / partial / stub / absent), with file paths:
    - Intelligence store (`src/venruk/intelligence/`): what event types does it persist
      today? Is anything append-only? Any outcome/feedback records?
    - Fix agent (`src/venruk/product/.../fix_agent`): current loop shape — does it apply,
      re-run validation, and record results (PV-02 precursor)? What autonomy controls exist?
    - Passport & blueprint artifacts (PC-07 / M027 / M028 paths): what does a passport
      contain today? Any attribution of who/what generated code? Any signing/hashing?
    - MCP module (bottom layer of the architecture diagram): server or client? What tools
      are exposed today, to whom?
    - Copilot (`src/venruk/product/.../copilot`): capabilities, model routing, tool access.
    - Decision Queue: ranking logic, any per-PR cap or noise control.
    - Scanners L1/L2 reality: which checks are deterministic (no model call) vs
      model-backed? Where is the ImportGraph/semantic graph consumed beyond G-25?
    - Learning (`product/learning`, PC-08): what feedback signals are captured today?
0.2 Anything the report describes that the tree contradicts: list it under
    "Report corrections" in the deliverable.

## PHASE 1 — CAPABILITY MAP (CONFIRM OR CORRECT THESE HYPOTHESES)

Below is the strategy capability set with pre-mapped hypotheses onto existing programs.
For each: confirm the mapping, correct it, or reject it — citing files. The strategy names
are for planning continuity; where an existing Venruk concept already covers one, keep the
Venruk name and say so.

| # | Strategy capability | Hypothesized existing home | Expected delta |
|---|--------------------|---------------------------|----------------|
| A1 | Continuous Risk Ledger — per-file/path/module risk, event-sourced, incident back-propagation | Intelligence store + scan history (K-06) + PV-03 outcome learning | Append-only risk-event schema; decay rules; incident→path weighting |
| A2 | Agent Provenance Chain — every change attributed to human/agent+model+task, tamper-evident | Intelligence store snapshots; fix agent job records | Attribution fields on all fix/finding/scan events; hash chaining |
| A3 | Remediation Trust Ladder — per-rule, per-repo fix confidence; earned autonomy stages | Fix agent + PR-04 fix-on-PR + PV-02 fix-with-proof | Confidence table; graduation/demotion policy; approval-stage wiring into Execution workspace |
| A4 | Fleet Immune System — confirmed pattern in one repo → detection+fix template fleet-wide | Fleet/portfolio programs + PV-01 portfolio PR intelligence | Vaccine schema (signature, template, confidence); propagation job |
| A5 | 4-layer pipeline + hard noise budget | Scanners (L1/L2) → fix agent + PR-03 sandbox (L3) → intelligence store (L4); Decision Queue for budget | Explicit layer contract doc; per-PR ranked cap in review agent v1 (PR-02) — this directly serves the <3 min G-23 north star |
| B1 | Counterfactual Replay — replay past incidents against current code | None expected (post-GA) | Incident capture format decided now (see Phase 2 bucket 2) |
| B2 | Intent Ledger — ticket→decision→code→outcome linkage | Knowledge objects (PC-07), knowledge workspace | Intent-node schema; issue-tracker ingestion (post-GA build, schema now) |
| B3 | Pre-Mortem Forecasts — risk forecast at planning stage | None expected; adjacent to post-GA DPO sprint-plan features | Post-GA; consumes A1 history |
| B4 | Autonomy Credit Score — per-contributor (human/agent) per-domain trust from outcomes | None expected | Post-GA; computable only if A2 attribution + PV-03 outcomes are captured from GA day one |
| B5 | Herd Immunity Network — opt-in anonymized cross-org vaccine exchange | None expected | Post-GA; A4 vaccine schema must anticipate anonymization boundary |
| B6 | Provenance Passport — cryptographically verifiable attestation: which agents/models produced what, which reviews/policies it passed; audit-grade (EU AI Act) | **Existing passport artifact (M028) + PV-04 executive triggers + P-08 compliance mode** | Upgrade, not new build: add AI-attribution + verification hashes + policy-evidence fields to the passport schema. Likely the single highest-leverage delta in this document |
| C1 | Fleet Orchestration Governance — permission envelopes, budgets, kill switches, live agent registry | Entitlements/tier gates (partial precedent) | Post-GA roadmap |
| C2 | Self-Healing Runtime Loop — telemetry→diagnose→verified fix→canary→outcome | P-07 metrics/tracing is the ingestion foundation | Post-GA; require OTel-compatible ingestion interface noted in P-07 design |
| C3 | Engineering Economics Engine — cost/risk/value per module; debt as ledgered liability | Reports (K-05) + executive artifacts (PV-04) as surface | Post-GA; consumes A1 |
| C4 | Regulatory Compliance Compiler — policy packs (EU AI Act, DPDP, SOC2) gating merges, emitting passport evidence | **P-08 compliance mode** | Confirm P-08 scope; design policy-pack format so P-08 compliance mode is its v1, not a dead end |
| C5 | Organizational Twin — simulate codebase+fleet+team to forecast decisions | None | Post-GA; query layer over existing stores, no new store |
| C6 | Semantic Contract Layer — machine-checkable intent contracts surviving rewrites | Knowledge objects adjacency | Post-GA; contract format sketch only |
| M1 | MCP server mode — expose read-only intelligence (risk, findings, graph, passport, intent) as MCP tools to Claude Code / Cursor / Copilot | Existing MCP module | Assess distance from current state; this makes every AI coding tool a Venruk surface |
| M2 | Agent governance dogfooding — Venruk's own fix agent is the first entry in the A2 chain and first holder of a B4 score | Fix agent | Attribution + bounds (max iterations, cost budget, path permissions) recorded per job |

## PHASE 2 — THREE-BUCKET CLASSIFICATION

Sort every row above into exactly one bucket. This is the heart of the deliverable.

**Bucket 1 — ALIGNED (GA plan already covers it).** No new work; state which sprint/track
delivers it and whether the existing spec fully satisfies the strategic intent. Expected
majority residents: A3/A5-L3 (PR-03/PR-04/PV-02), A4 (PV-01), A1-partial (PV-03), B6-v1
(M028/PV-04/P-08).

**Bucket 2 — SCHEMA-NOW, BUILD-LATER.** The critical bucket. Data-model and interface
decisions that must be made *during* P-06→P-08 (where the relevant modules are being
hardened anyway) so post-GA capabilities need no teardown. These must be near-zero
implementation cost — fields, event types, formats — never features. Candidates to assess:
- Attribution fields (actor type human/agent, model id, task ref) on intelligence-store
  events and fix-agent job records (serves A2, B4, B6, M2)
- Append-only outcome-event schema in PV-03 design (serves A1, B1, B3, C3)
- Vaccine schema in PV-01/fleet design with anonymization boundary marked (serves A4, B5)
- Passport schema extension: attribution + hashes + policy-evidence slots (serves B6, C4)
- Policy-pack format underlying P-08 compliance mode (serves C4)
- OTel-compatible ingestion note in P-07 observability design (serves C2)
- Per-PR noise-budget parameter in review agent v1 config (serves A5, G-23)
For each accepted item: exact target sprint, exact module/file, estimated cost (hours-level
honesty), and the future capability it unlocks. Reject any that risk GA timeline — say so.

**Bucket 3 — POST-GA ROADMAP.** Everything else (B1, B3, B4, B5, C1–C6 full builds, M1 if
Phase 0 shows the MCP module is far from server-ready). Sequence into a post-GA generation
plan with dependency edges (B4←A2+PV-03; B5←A4; C1←B4; C2←P-07; C3←A1; C5←A1+B2+B4+C3).
Recommend the first post-GA ship. Default hypothesis to confirm or argue against: the B6
passport upgrade (if not fully absorbed into Bucket 2) or M1 MCP server — both are
demoable, wedge-shaped, and compound the moat.

## PHASE 3 — AGENT & MCP POSITION (ONE PAGE, DECISION-READY)

3.1 State current agentic reality from Phase 0: what loops exist (fix agent, copilot),
    their bounds, their validation steps. Map against the L3 contract: propose → sandbox
    apply → re-run checks → confirm → surface. Name the gaps PR-03/PR-04 close.
3.2 MCP server assessment: what exposing read-only tools (`get_risk_profile`,
    `get_findings`, `get_dependency_graph`, `get_passport`, `query_intent`) would take
    given the current MCP module. Security posture: read-only, tier-gated via the
    entitlements work, no write tools in v1.
3.3 Recommendation with a cost estimate: Bucket 2 (thin server in P-08 alongside GitHub
    App GA) or Bucket 3 (first post-GA ship). Argue it; don't hedge.

## DELIVERABLE

One file: `docs/PRODUCTION_READINESS/FINAL_VENRUK_INTELLIGENCE.md` — planning only,
following existing FINAL_VENRUK_*.md conventions. Contents, in order:
1. Report corrections (Phase 0.2), if any
2. Verified capability map (Phase 1 table, corrected, with file citations)
3. Bucket 1 / 2 / 3 classification with per-item justification
4. Bucket 2 change-list formatted for direct inclusion into P-06/P-07/P-08 sprint scoping
5. Post-GA generation roadmap (Bucket 3) with dependency graph
6. Agent & MCP position paper (Phase 3)
7. Commercial mapping: which tier gates each capability; standing rule — intelligence is
   never metered per review; tiers gate depth, fleet size, and governance
8. Do-Not-Build list: anything here you judge premature, duplicative, or VPAS-hostile,
   with reasoning. Push back hard; the repo is ground truth, not this prompt.
9. Open questions for the founder, numbered

## REPORT FORMAT (END OF RESPONSE)

Report:
  Phase 0 verification: complete (N modules inspected, N corrections)
  Capability map: N confirmed / N corrected / N rejected
  Bucket 1: N items · Bucket 2: N items (est. total cost) · Bucket 3: N items
  FINAL_VENRUK_INTELLIGENCE.md: created
  GA plan conflicts: none | listed
  P-05 Wave 3: untouched
  Code changes: none
  Open questions: N
