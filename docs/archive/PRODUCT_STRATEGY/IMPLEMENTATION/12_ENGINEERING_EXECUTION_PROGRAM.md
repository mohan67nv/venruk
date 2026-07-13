# ==============================================================================
# Engineering Execution Program (EEP)
# Implementation Program — Product Strategy → Engineering Execution
# ==============================================================================

Version: 1.0

Status: Ready for Implementation

Owner: Venruk Product Board / Platform Engineering

Classification: Implementation Program (NOT architecture, NOT vision)

Consumes: VPAS (frozen) + `docs/PRODUCT_STRATEGY/02_ENGINEERING_EXECUTION_PLATFORM.md`

Primitives: `docs/PRODUCT_STRATEGY/08_PRODUCT_PRIMITIVES.md` (canonical)

==============================================================================

# 1. Purpose

Translate the Engineering Execution Platform product strategy into an
implementation-ready engineering program.

Engineering Intelligence → Engineering Execution.

The program delivers the runtime that safely diagnoses, plans, patches,
validates, commits, and learns — consuming existing VPAS services only.

This document is the canonical implementation guide for all Engineering
Execution work. Implementation can begin immediately after approval.

==============================================================================

# 2. Vision

Within seconds of a Pull Request or CI failure, Venruk opens an Engineering
Session, understands the repository, identifies Root Causes, generates
validated Patch Candidates, updates the Pull Request, and records the
Engineering Outcome into Engineering Memory.

Reviewing code is expected. Executing engineering safely is transformative.

==============================================================================

# 3. Relationship to VPAS

VPAS is FROZEN. This program:

- introduces NO new architectural layers
- introduces NO new ENG-* capabilities
- modifies NO coordinator contracts
- registers as a product capability in `venruk.product.registry`
  (non-VPAS `ProductCapabilityRegistry`), alongside PC-01…PC-05 + DDE

Consumed VPAS capabilities (existing only):

| Layer | ENG-* | Service consumed |
|---|---|---|
| Platform Core | ENG-0003 | Engineering Workspace (`venruk.workspace`) |
| Platform Core | ENG-0004 | Engineering Memory (`venruk.intelligence.memory_store`) |
| Platform Core | ENG-0005 | Snapshot Store (`venruk.contracts.snapshot`) |
| Platform Core | ENG-0006 | Event Bus (`venruk.contracts.event_bus`, `venruk.platform.event_spine`) |
| Platform Core | ENG-0007 | Contract Plane DTO/schema registration |
| Intelligence | ENG-0100 | Intelligence Coordinator (`derive_intelligence`) |
| Intelligence | ENG-0103/0104/0105 | Security / Architecture / Quality intelligence |
| Intelligence | ENG-0111 | AI Intelligence — ModelRouter (`venruk.ai.router`) |
| Reasoning | ENG-0201/0213 | Reasoning Coordinator + Runtime |
| Reasoning | ENG-0206 | Decision Intelligence (comparative + ROI) |
| Reasoning | ENG-0209 | Recommendation Engine |
| Reasoning | ENG-0210 | Reasoning Explainability (evidence refs) |
| Reasoning | ENG-0211 | Reasoning Governance (human-review gates) |
| Experience | ENG-0305/0308 | Decision actions, Workspace session memory |
| Presentation | ENG-0412 | GitHub PR Renderer (`venruk.copilot.integrations`) |
| Engineering OS | ENG-0702 | Workflow Engine |
| Engineering OS | ENG-0704 | Job Engine (`venruk.app.job_orchestrator`) |
| Engineering OS | ENG-0705 | Agent Runtime (`venruk.autonomous.engine`) |
| Engineering OS | ENG-0706 | Automation Engine (`venruk.fixes.autonomous`) |
| Engineering OS | ENG-0712 | Command Bus |
| Engineering OS | ENG-0714 | Feature Flags |
| Enterprise | ENG-0805/0807 | Policy engine, Audit platform |

Build-order compliance: the program sits ABOVE the coordinator chain and
calls DOWN through `PlatformCoreCoordinator` delegation seams only. It never
imports scanner internals directly (import law preserved).

==============================================================================

# 4. Relationship to Product Strategy

| Strategy source | This program implements |
|---|---|
| `02_ENGINEERING_EXECUTION_PLATFORM.md` EEP-01…EEP-08 | All eight core components |
| `08_PRODUCT_PRIMITIVES.md` | Engineering Session, Root Cause, Fix Plan, Patch Candidate, Validation Result, Confidence Score, Engineering Outcome |
| `01_PRODUCT_ROADMAP.md` Phase 2 | Flagship post-MVP program |
| `05_GEN10_TRANSITION.md` Program 2 | Produces Engineering Outcomes (Gen10 evidence) |

Product Primitives are the ONLY vocabulary used. No new terminology.

==============================================================================

# 5. Runtime Architecture

```
GitHub PR / CI failure / CLI request
        │
        ▼
┌─ Engineering Session Runtime ──────────────────────────────┐
│  session id · repo · sha · branch · org · user · flags     │
└──────────────┬─────────────────────────────────────────────┘
               ▼
  Workspace Runtime            ← ENG-0003 WorkspaceService (ADR-012 seam)
               ▼
  IntelligenceBundle           ← ENG-0100 derive_intelligence()
               ▼
  Root Cause Engine            ← correlation-stage root causes + GA-7E RootCauseTracer
               ▼
  Impact Analysis              ← Knowledge Graph + ReachabilityAnalyzer + AttackPathBuilder
               ▼
  Fix Planner                  ← ENG-0206 Decision Intelligence + ENG-0209 Recommendations
               ▼
  Multi-Candidate Patch Gen    ← AiFixAgent + FixEngine + ModelRouter (ENG-0111)
               ▼
  Validation Runtime           ← FixValidationPipeline (4-level) + arch rules + benchmarks
               ▼
  Confidence Engine            ← GA-7E ConfidenceAggregator + OLP calibration inputs
               ▼
  Git Runtime                  ← fixes/github_pr + core/git + ENG-0412 renderer
               ▼
  CI Recovery Runtime          ← review-pr gate signals + ENG-0702 workflow
               ▼
  Learning Runtime             ← Gen3 LearningFabric OutcomeEngine + feedback
               ▼
  Engineering Memory Update    ← ENG-0004 EngineeringMemoryStore + memory bridge
               ▼
  Organization Learning        → OutcomeRecorded event on ENG-0006 event spine
```

All human-approval gates enforced by ENG-0211 Reasoning Governance +
`AutonomousRemediationEngine` state machine (`awaiting_approval`, never
auto-merged without policy).

==============================================================================

# 6. Dependency Graph

```
ENG-0003 ─┐
ENG-0100 ─┼─► Session/Workspace ─► RootCause ─► Impact ─► FixPlanner
ENG-0005 ─┘                                                   │
ENG-0111 ──────────────► PatchGenerator ◄─────────────────────┘
                              │
FixValidationPipeline ◄───────┘
                              │
ConfidenceEngine ◄── OLP calibration (program 14, soft dep)
                              │
GitRuntime (ENG-0412) ◄───────┘
                              │
ENG-0004 / ENG-0006 ◄── LearningRuntime (Gen3 fabric)
```

Hard deps: VPAS Parts 02–07 (all delivered through Sprint 11).
Soft dep: Program 14 (calibrated confidence) — EEP ships with GA-7E
confidence first; calibration plugs in without interface change.

==============================================================================

# 7. Runtime Flow (canonical sequence)

1. Trigger (`pr.opened`, `ci.failed`, `venruk execute`) creates
   `EngineeringSession` (status `open`).
2. `WorkspaceService.build()` (ADR-012) returns immutable
   `EngineeringWorkspace`; session records `snapshot_id`.
3. `derive_intelligence(workspace)` yields `IntelligenceBundle`.
4. Root Cause Engine folds findings → `RootCause[]` (evidence + confidence,
   scanner-independent per primitive definition).
5. Impact Analysis annotates each Root Cause with blast radius from the
   Knowledge Graph and reachability verdicts.
6. Fix Planner emits `FixPlan` per Root Cause (strategy, priority, deps,
   risk, expected outcome) using comparative decisions (ENG-0206).
7. Patch Generator produces 1–5 `PatchCandidate`s via ModelRouter; each
   carries complexity/perf/arch/security impact + generation confidence.
8. Validation Runtime executes compile → tests → security rescan →
   architecture rules → benchmarks → regression on each candidate
   (extends the existing 4-level `FixValidationPipeline`).
9. Confidence Engine scores each validated candidate; policy thresholds:
   `>= 0.90` auto-apply-eligible, `0.60–0.89` human review,
   `< 0.60` discard (mirrors existing fix CLI gates).
10. Git Runtime creates branch/commit/push, updates or opens the PR,
    posts the ENG-0412-rendered summary comment.
11. CI Recovery Runtime watches the gate result; on failure it may loop
    once back to step 7 (attempt counter from `RemediationStore`,
    max 3 per finding — existing `_MAX_ATTEMPTS`).
12. Outcome (`merged | rejected | regression | rollback | deferred`)
    recorded; Learning Runtime writes to Engineering Memory and emits
    `execution.outcome.recorded` on the event spine.
13. Session closes with full trace.

==============================================================================

# 8. Module Responsibilities

| Module | Responsibility | Reuse or New |
|---|---|---|
| `session.py` | Engineering Session lifecycle + IDs + trace | NEW (thin) |
| `workspace.py` | Session→Workspace binding | REUSE `app.workspace_service` |
| `root_cause.py` | Fold findings into Root Causes | REUSE correlation root causes + `intelligence.explainability.trace.RootCauseTracer`; NEW facade |
| `impact.py` | Blast radius per Root Cause | REUSE `intelligence.graph`, `reachability_analyzer`; NEW facade |
| `fix_planner.py` | FixPlan per Root Cause | NEW (composes ENG-0206/0209) |
| `patch_generator.py` | Multi-candidate generation | REUSE `intelligence.fixer.AiFixAgent`, `fixes.engine.FixEngine`; NEW ranking wrapper |
| `validation.py` | Candidate validation pipeline | REUSE `intelligence.fix_validation.FixValidationPipeline`; EXTEND with arch/bench stages |
| `confidence.py` | Execution confidence | REUSE `intelligence.explainability.confidence.ConfidenceAggregator`; NEW composition |
| `git_runtime.py` | Branch/commit/push/PR ops | REUSE `fixes.github_pr`, `core.git`, `copilot.integrations.github` |
| `ci_recovery.py` | CI-failure → repair loop | NEW (consumes `cli.commands.ci` gate semantics + ENG-0702) |
| `learning.py` | Outcome → memory + events | REUSE `learning.fabric`, `learning.engines.OutcomeEngine`, `platform.engineering_memory_bridge` |
| `facade.py` | Product facade + registry entry | NEW (pattern: `product/fix_agent/facade.py`) |

==============================================================================

# 9. Repository Mapping (evidence — reuse before build)

| Existing module | Role in EEP | Status today |
|---|---|---|
| `src/venruk/app/workspace_service.py` | Workspace Runtime | implemented (ADR-012) |
| `src/venruk/app/scan_service.py` | Scan trigger path | implemented |
| `src/venruk/intelligence/fixer.py` (`AiFixAgent`) | Patch generation core | MVP (PC-03) |
| `src/venruk/fixes/engine.py` (`FixEngine`) | Deterministic patch strategies | implemented |
| `src/venruk/fixes/agent_fix.py` | Legacy agent path | fold into generator (do NOT duplicate) |
| `src/venruk/fixes/autonomous.py` (`AutonomousRemediationEngine`, `RemediationStore`) | Approval state machine + attempts ledger | partial (ENG-0706) |
| `src/venruk/intelligence/fix_validation.py` | Validation Runtime base | implemented (4-level) |
| `src/venruk/fixes/github_pr.py` | Git Runtime PR creation | implemented |
| `src/venruk/core/git.py` | changed files / repo ops | implemented |
| `src/venruk/copilot/integrations/github.py` | PR comment rendering (ENG-0412) | implemented |
| `src/venruk/intelligence/explainability/` (GA-7E) | RootCauseTracer, ConfidenceAggregator, EvidenceGraph | implemented |
| `src/venruk/intelligence/reachability_analyzer.py` | Impact reachability | implemented |
| `src/venruk/learning/{fabric,engines,feedback}.py` | Learning Runtime | implemented (Gen3, unwired) |
| `src/venruk/intelligence/memory_store.py` | Memory update (ENG-0004) | partial |
| `src/venruk/platform/engineering_memory_bridge.py` | Session→memory bridge | implemented |
| `src/venruk/engineering_os/command_bus.py` | Command dispatch (ENG-0712) | partial |
| `src/venruk/cli/commands/{fix,ci}.py` | CLI surface + gate semantics | implemented |
| `src/venruk/product/fix_agent/facade.py` | PC-03 facade pattern | MVP |

==============================================================================

# 10. Required Reuse (mandatory)

1. `WorkspaceService` is the ONLY workspace composition seam (ADR-012).
2. `FixValidationPipeline` is the ONLY validation entry; new stages extend
   it — no parallel validator.
3. `RemediationStore` is the ONLY attempts/approval ledger.
4. `fixes/github_pr.py` + `core/git.py` are the ONLY Git write paths;
   GitHub integration exists ONLY in Git Runtime (per EEP-07).
5. All LLM calls route through ModelRouter (ENG-0111) — closes the
   audit-identified bypasses in `fixes/agent_fix.py` and `intelligence/fixer.py`.
6. Evidence refs use ENG-0210 `EvidenceRef`; no new evidence type.
7. Outcome learning writes via Gen3 `OutcomeEngine` + `EngineeringMemoryStore`;
   no new memory store.

==============================================================================

# 11. New Modules (only where no equivalent exists)

| New module | Justification (audit-verified absence) |
|---|---|
| `product/execution/session.py` | No Engineering Session runtime object exists (session is a diagram/runtime context only) |
| `product/execution/fix_planner.py` | FixPlan primitive has no owner; ENG-0206 emits decisions, not repair strategies |
| `product/execution/patch_ranking.py` | Multi-candidate ranking absent (single-candidate today) |
| `product/execution/ci_recovery.py` | No CI-failure→repair loop exists (gate only blocks) |
| `product/execution/confidence.py` | Composition of aggregator + calibration absent |
| `product/execution/facade.py` + routes + CLI | Product surface |

Everything else is facade/extension over existing modules.

==============================================================================

# 12. Package Structure

```
src/venruk/product/execution/
    __init__.py
    facade.py             # EngineeringExecutionService (singleton getter)
    session.py            # EngineeringSession + SessionStore (JSONL, .venruk/store/)
    root_cause.py         # RootCauseService (facade)
    impact.py             # ImpactAnalysisService (facade)
    fix_planner.py        # FixPlanner
    patch_generator.py    # PatchCandidateGenerator (wraps AiFixAgent/FixEngine)
    patch_ranking.py      # CandidateRanker
    validation.py         # ExecutionValidationRuntime (extends FixValidationPipeline)
    confidence.py         # ExecutionConfidenceEngine
    git_runtime.py        # GitRuntime
    ci_recovery.py        # CiRecoveryRuntime
    learning.py           # ExecutionLearningRuntime
    models.py             # DTOs (below)

src/venruk/dashboard/routes/execution_routes.py   # /v1/api/product/execution/*
src/venruk/cli/commands/execute.py                # venruk execute / venruk repair
tests/unit/product/execution/                     # per-module green tests
tests/architecture/test_execution_import_law.py   # product import law
```

==============================================================================

# 13. API Contracts

Pattern: existing `dashboard/routes/product_routes.py` (feature-flag guarded).

| Method | Route | Purpose |
|---|---|---|
| POST | `/v1/api/product/execution/sessions` | Open Engineering Session |
| GET | `/v1/api/product/execution/sessions/{id}` | Session state + trace |
| POST | `/v1/api/product/execution/sessions/{id}/plan` | Root causes + fix plans |
| POST | `/v1/api/product/execution/sessions/{id}/patches` | Generate candidates |
| POST | `/v1/api/product/execution/patches/{id}/validate` | Run validation |
| POST | `/v1/api/product/execution/patches/{id}/apply` | Git Runtime (policy-gated) |
| POST | `/v1/api/product/execution/sessions/{id}/outcome` | Record outcome |
| GET | `/v1/api/product/execution/outcomes` | Outcome history (org-scoped) |

CLI: `venruk execute <path>` (full pipeline, assisted), `venruk repair <finding-id> --auto`
(extends existing `venruk fix`), `venruk ci recover` (Phase 3).

All responses: `{"status": "ok", "schema": "<dto>/1.0", ...}` per existing
product route conventions.

==============================================================================

# 14. Events

Emitted on ENG-0006 event spine (existing `FaceEvent`/lifecycle envelope):

| Event | Payload core |
|---|---|
| `execution.session.opened` | session_id, repo, sha, trigger |
| `execution.root_cause.identified` | session_id, root_cause_id, finding_count, confidence |
| `execution.plan.created` | session_id, fix_plan_id, strategy, risk |
| `execution.patch.generated` | patch_id, candidate_rank, confidence |
| `execution.patch.validated` | patch_id, verdicts{compile,tests,security,arch,bench,regression} |
| `execution.patch.applied` | patch_id, branch, pr_url |
| `execution.ci.recovery_attempted` | session_id, attempt_n |
| `execution.outcome.recorded` | outcome_id, final_outcome, confidence_accuracy |

`execution.outcome.recorded` is the contract consumed by Program 14.

==============================================================================

# 15. DTOs

All frozen dataclasses, versioned, registered with Contract Plane (ENG-0007)
descriptor list; evidence via ENG-0210 `EvidenceRef`.

```
EngineeringSession        engineering-session/1.0
  session_id, repository, commit_sha, branch, workspace_snapshot_id,
  organization, user, trace_id, feature_flags, status, created_at

RootCause                 root-cause/1.0
  root_cause_id, session_id, title, folded_finding_ids[], category,
  evidence_refs[], confidence, impact_ref

ImpactAnalysis            impact-analysis/1.0
  root_cause_id, affected_components[], reachability, attack_paths_n,
  blast_radius_score

FixPlan                   fix-plan/1.0
  fix_plan_id, root_cause_id, repair_strategy, priority, dependencies[],
  affected_components[], risk, expected_outcome

PatchCandidate            patch-candidate/1.0
  patch_id, fix_plan_id, rank, diff, complexity, performance_impact,
  architecture_impact, security_impact, generation_confidence

ValidationResult          validation-result/1.0
  patch_id, compile, tests, security, architecture, benchmarks,
  regression, quality_gates, passed, details{}

ConfidenceScore           confidence-score/1.0
  patch_id, historical_success, repository_similarity, architecture,
  regression_risk, validation, security, coverage, overall,
  recommended_action  # auto_apply | human_review | discard

EngineeringOutcome        engineering-outcome/1.0
  outcome_id, session_id, patch_id, final_outcome, pr_url,
  confidence_predicted, confidence_actual, learning_metadata{}
```

==============================================================================

# 16. State Model

```
Session:  open → analyzing → planning → patching → validating
          → awaiting_approval → applying → ci_watch → closed
          (any) → failed

Patch:    generated → validated | validation_failed
          validated → approved | rejected | auto_approved(policy)
          approved  → applied → merged | regression | rolled_back

Outcome:  merged | rejected | regression | rollback | improvement | deferred
```

`awaiting_approval` and attempts ledger reuse `RemediationStore` states —
one state machine, no duplicate.

==============================================================================

# 17. Engineering Session Flow

Session is the top-level Product Primitive binding everything:

```
trigger → EngineeringSession(open)
  workspace_snapshot_id pinned (immutability guarantee, ENG-0005)
  every DTO carries session_id + trace_id
  session memory recorded via engineering_memory_bridge (ENG-0308 pattern)
  close → outcome + full trace persisted to .venruk/store/execution_sessions.jsonl
```

Sessions never mutate the workspace; re-analysis opens a new snapshot.

==============================================================================

# 18. Failure Handling

| Failure | Handling |
|---|---|
| Workspace build fails | Session → failed; no partial execution |
| No eligible root cause | Session closed `deferred`, report only |
| All candidates fail validation | Session `awaiting_approval` with report; never force-apply |
| Git push rejected | Retry once; then outcome `deferred` + event |
| CI recovery loop exhausted (3) | `max_attempts_exceeded` (RemediationStore), human escalation |
| LLM provider outage | ModelRouter fallback chain; else deterministic FixEngine only |
| Regression detected post-merge | Outcome `regression`; rollback via Git Runtime; learning records negative outcome |

No failure path may skip Engineering Memory update.

==============================================================================

# 19. Observability

- Every stage logs via existing pipeline logging conventions
  (`pipeline_stage_start/complete` style keys: `execution_stage_*`).
- Session trace: ordered event list persisted with session.
- Metrics (SLO monitor, ENG-0112): sessions/day, stage latencies,
  validation pass rate, auto-apply rate, regression rate.
- ENG-0212 Reasoning Observability traces reused for reasoning calls.
- Audit: every apply/approve/reject → ENG-0807 Audit Platform record.

==============================================================================

# 20. Security

- Patch diffs scanned by security rescan stage before apply (existing
  FixValidationPipeline behavior).
- Prompt paths guarded by `copilot/security/prompt_guard.py` patterns.
- Git credentials only in Git Runtime; never in session store.
- ENG-0805 enterprise policy can disable auto-apply per org/tier.
- No secrets in DTOs, events, or JSONL stores (existing store policy).

==============================================================================

# 21. Configuration

`venruk.yml` additions (product namespace, no VPAS config change):

```yaml
product:
  execution:
    auto_apply_threshold: 0.90
    review_threshold: 0.60
    max_candidates: 5
    max_ci_recovery_attempts: 3
    allowed_strategies: [dependency_upgrade, config_fix, lint_fix, security_patch]
```

==============================================================================

# 22. Feature Flags

| Flag | Gates |
|---|---|
| `product.execution` | Whole program (routes, CLI, runtime) |
| `product.execution.auto_apply` | Phase 2 trusted auto-fixes |
| `product.execution.ci_recovery` | Phase 3 CI recovery loop |

Registered in `venruk.product.feature_flags`; runtime checks via
ENG-0714 where org-scoped.

==============================================================================

# 23. Testing Strategy

| Layer | Tests |
|---|---|
| Unit | Each module in `tests/unit/product/execution/` (session, planner, ranking, confidence, git mock) |
| Contract | DTO schema versions in contract-plane drift guard |
| Integration | Fixture repo: seeded finding → session → validated patch → mock PR |
| Architecture | Import law: `product.execution` imports coordinators/facades only; ModelRouter-only LLM gate test |
| Regression | Existing 1262-test gate stays green; `venruk fix` CLI backward compatible |
| Dogfood | `venruk execute .` on venruk itself in CI (report-only mode) |

Gate naming convention: `test_execution_phase_e<N>_green.py`.

==============================================================================

# 24. Migration Strategy

1. `venruk fix` CLI delegates internally to EEP facade (no user-facing break).
2. `fixes/agent_fix.py` direct-provider path deprecated → generator wrapper
   (one release with warning, then removal; PR-learning entry per gate).
3. PC-03 product record updated: `consumes_eng` extended; facade re-exports
   EEP session API.
4. No data migration: new JSONL stores are additive.

==============================================================================

# 25. Implementation Phases

| Phase | Name | Content |
|---|---|---|
| E1 | Session + Plumbing | session.py, models.py, facade, routes, flags, events |
| E2 | Diagnosis | root_cause.py, impact.py (facades over existing engines) |
| E3 | Planning + Generation | fix_planner, patch_generator, ranking (ModelRouter-only) |
| E4 | Validation + Confidence | validation extension (arch/bench stages), confidence.py |
| E5 | Git + Assisted Fixes | git_runtime, PR update flow — **Strategy Phase 1 GA** |
| E6 | Trusted Auto-Fixes | auto_apply policy path — **Strategy Phase 2** |
| E7 | CI Recovery | ci_recovery loop — **Strategy Phase 3** |
| E8 | Learning wire | learning.py + outcome events — feeds Program 14 (**Phase 4 seam**) |

==============================================================================

# 26. Sprint Plan

| Sprint | Phases | Exit gate test |
|---|---|---|
| EX-1 | E1 + E2 | `test_execution_phase_e1_green`, `_e2_green` |
| EX-2 | E3 | `_e3_green` (candidates ranked, router-only asserted) |
| EX-3 | E4 | `_e4_green` (validation matrix + confidence) |
| EX-4 | E5 | `_e5_green` + dogfood assisted run — **release: Assisted Fixes** |
| EX-5 | E6 + E7 | `_e6/_e7_green` — **release: Auto-Fix + CI Recovery** |
| EX-6 | E8 + hardening | `_e8_green`, SLO dashboards, sign-off doc |

Each sprint ends with full test gate + `make validate-pr-learning` discipline.

==============================================================================

# 27. Acceptance Criteria

- [ ] All eight EEP components operational behind `product.execution`
- [ ] Every LLM call verifiably through ModelRouter (architecture test)
- [ ] Zero new ENG-* entries; zero VPAS coordinator changes
- [ ] `RemediationStore` is sole approval/attempt ledger
- [ ] Validation cannot be bypassed on any apply path (test-enforced)
- [ ] Outcome recorded for 100% of closed sessions
- [ ] `execution.outcome.recorded` consumed successfully by Program 14 stub
- [ ] Existing test gate green; import law green; dogfood green

==============================================================================

# 28. Exit Criteria

Program complete when: Strategy Phases 1–3 shipped behind flags, Phase 4
learning seam live, one full quarter of dogfood outcomes recorded, and
sign-off doc `EXECUTION_PROGRAM_SIGNOFF.md` published under
`docs/PRODUCT_STRATEGY/IMPLEMENTATION/`.

==============================================================================

# 29. Success Metrics

Root Cause accuracy · Repair success rate · Validation pass rate ·
Auto-repair rate · Merge success rate · Regression rate (< 2%) ·
Confidence accuracy (predicted vs actual) · Mean time to repair ·
Developer time saved · Engineering Memory growth rate.

==============================================================================

# Final Validation

✓ VPAS unchanged — product layer only, coordinator seams consumed
✓ Product Strategy preserved — EEP-01…08 mapped 1:1
✓ Repository modules reused — 18 existing modules mapped (§9)
✓ ENG-* reuse — 20+ capabilities consumed, none created
✓ No duplicate runtimes — single validator/ledger/git-path mandated (§10)
✓ Build order respected — flows down the coordinator chain
✓ Product Primitives used verbatim
✓ Gen10 NOT implemented — outcomes only PREPARE Gen10 (Program 14 seam)

==============================================================================

END
