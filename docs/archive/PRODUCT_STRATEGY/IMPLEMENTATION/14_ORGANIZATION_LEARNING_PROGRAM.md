# ==============================================================================
# Organization Learning Program (OLP)
# Implementation Program — Engineering Outcomes → Engineering Wisdom
# ==============================================================================

Version: 1.0

Status: Ready for Implementation

Owner: Venruk Product Board / Platform Engineering

Classification: Implementation Program (NOT architecture, NOT vision)

Consumes: VPAS (frozen) + `docs/PRODUCT_STRATEGY/04_ORGANIZATION_LEARNING.md`

Primitives: `docs/PRODUCT_STRATEGY/08_PRODUCT_PRIMITIVES.md` (canonical)

Depends on: Program 12 (Execution outcomes) + Program 13 (Knowledge publications)

Prepares: Gen10 (ENG-0900–0907) — WITHOUT implementing it

==============================================================================

# 1. Purpose

Translate the Organization Learning product strategy into an
implementation-ready engineering program.

Engineering Outcomes → Engineering Memory → Organization Learning →
Engineering Wisdom.

This is the bridge between MVP and Gen10. It closes the learning loop the
architecture audit identified as missing: outcomes, prediction validation,
recommendation validation, and confidence calibration exist as fragments
(Gen3 `learning/`) but are not wired into a continuous loop.

==============================================================================

# 2. Vision

Every engineering action becomes organizational knowledge. Every accepted or
rejected repair improves future recommendations. Confidence becomes
calibrated engineering confidence, not AI optimism. Organizations never
solve the same problem twice.

==============================================================================

# 3. Relationship to VPAS

VPAS is FROZEN. This program:

- introduces NO new architectural layers
- does NOT implement any ENG-09xx capability (Gen10 stays 0% by design)
- promotes NO catalog entries; wiring depth only
- registers as a product capability in `venruk.product.registry`

Consumed VPAS capabilities:

| Layer | ENG-* | Service consumed |
|---|---|---|
| Platform Core | ENG-0004 | Engineering Memory (`memory_store` — canonical store) |
| Platform Core | ENG-0005/0006 | Snapshots, Event Bus (outcome events in) |
| Platform Core | ENG-0007 | Contract Plane DTO registration |
| Intelligence | ENG-0100 | Intelligence Coordinator (wisdom exposure to bundle) |
| Intelligence | ENG-0109 | Memory Intelligence (fingerprints, similarity) |
| Intelligence | FleetPatternAggregator | anonymized cross-repo pattern stats |
| Reasoning | ENG-0207 | Prediction Engine (validation targets) |
| Reasoning | ENG-0209 | Recommendation Engine (validation targets + calibrated input) |
| Reasoning | ENG-0210/0211 | Evidence + governance |
| Experience | ENG-0305 | Decision actions (accept/reject signals) |
| Presentation | ENG-0401/0402 | Learning widgets via projection |
| Engineering OS | ENG-0703/0704 | Scheduled learning jobs |
| Engineering OS | ENG-0714 | Feature Flags |
| Enterprise | ENG-0801/0807 | Org scoping, audit |

The Gen3 learning package (`venruk.learning`) is the REQUIRED runtime core —
this program wires it through coordinator seams instead of leaving it
fleet-CLI-only (audit finding).

==============================================================================

# 4. Relationship to Product Strategy

| Strategy element | Implemented as |
|---|---|
| Outcome Runtime | `OutcomeRuntime` consuming `execution.outcome.recorded` |
| Learning Runtime | Gen3 `LearningFabric` orchestration, session-scoped |
| Pattern Discovery | Gen3 `PatternEngine` + `FleetPatternAggregator` (reused) |
| Confidence Calibration | `ConfidenceCalibrator` (predicted vs actual per outcome) |
| Engineering Wisdom | `WisdomService` — validated lessons over memory + patterns |
| Historical Learning | Gen3 `HistoricalSearchEngine` + `TimelineIndex` (reused) |
| Repository Evolution | `intelligence/evolution/engine.py` (reused, flag-gated) |
| Recommendation Validation | `RecommendationFeedbackEngine` wired to ENG-0209 outcomes |
| Continuous Improvement | Calibration feedback into reasoning inputs |

`pr_issue_learning_dataset.json` becomes a seed corpus ingested by the
Outcome Runtime (registry doc already designates it as the seed dataset).

==============================================================================

# 5. Runtime Architecture

```
Sources: execution.outcome.recorded (P12) · knowledge.*.published (P13)
         decision actions (ENG-0305) · CI gates · PR-learning seed corpus
        │
        ▼
┌─ Outcome Runtime ───────────────────────────────────────────┐
│  normalize → OutcomeRecord (canonical primitive)            │
└──────────────┬──────────────────────────────────────────────┘
               ▼
  Engineering Memory Update      ← ENG-0004 store + ENG-0109 fingerprints
               ▼
  Learning Runtime               ← Gen3 LearningFabric (engines orchestration)
        ├─► Pattern Discovery    ← PatternEngine + FleetPatternAggregator
        ├─► Recommendation Validation ← RecommendationFeedbackEngine → ENG-0209
        ├─► Prediction Validation     ← NEW: backtest ENG-0207 forecasts vs outcomes
        └─► Confidence Calibration    ← NEW: predicted vs actual model
               ▼
  Wisdom Service                 ← lessons: validated, evidence-backed heuristics
               ▼
  Consumers: Reasoning inputs (ENG-0201 context) · Execution confidence (P12)
             Knowledge Objects (P13) · learning widgets · Gen10 (future)
```

==============================================================================

# 6. Dependency Graph

```
Program 12 outcomes ──► OutcomeRuntime ──► ENG-0004 Memory
Program 13 publications ─┘                     │
ENG-0305 decision actions ─┘                   ▼
                                    LearningRuntime (Gen3 fabric)
                                    ├── PatternEngine (reuse)
                                    ├── FeedbackEngine (reuse) ─► ENG-0209
                                    ├── PredictionValidator (new) ─► ENG-0207
                                    └── ConfidenceCalibrator (new) ─► P12 confidence
                                               ▼
                                        WisdomService
                                               ▼
                              lessons → IntelligenceBundle · Knowledge Objects
```

Ordering per strategy: Organization Learning depends on BOTH Execution
(evidence) and Knowledge Publishing (publications as learning source).
Without Program 12 outcomes, OLP runs on seed corpus + decision actions only
(degraded but functional — enables early build).

==============================================================================

# 7. Runtime Flow

1. Outcome Runtime subscribes to the event spine; every
   `execution.outcome.recorded`, publication event, and decision action is
   normalized into an `OutcomeRecord`.
2. Memory update: outcome appended to Engineering Memory (ENG-0004) keyed by
   repo fingerprint (ENG-0109); org-scoped.
3. On schedule (ENG-0703) or `venruk learn`, the Learning Runtime opens an
   Engineering Session (kind `learning_run`) and executes:
   a. Pattern Discovery — recurring problems, drift, hotspots, CI-failure
      patterns (Gen3 PatternEngine over the outcome window).
   b. Recommendation Validation — match ENG-0209 recommendations to
      outcomes; label accepted/rejected/regression; adjust per-strategy
      priors via `RecommendationFeedbackEngine`.
   c. Prediction Validation — compare past ENG-0207 forecasts against
      realized metrics; store accuracy per prediction class (closes the
      audit-identified "no backtest loop" gap).
   d. Confidence Calibration — fit calibration curve (predicted confidence
      vs actual success) per strategy/repo-class; publish
      `CalibrationModel` consumed by Program 12 Confidence Engine.
4. Wisdom Service distills validated, recurring, evidence-backed findings
   into `WisdomEntry` lessons (e.g. "this org prefers gradual migrations" —
   only when supported by ≥N outcomes above confidence floor).
5. Lessons exposed:
   - to Reasoning as context input (via IntelligenceBundle enrichment —
     read path through ENG-0100, no coordinator change),
   - to Program 13 as Knowledge Objects (`learning.lesson.recorded` event),
   - to dashboards via projection widgets.
6. `venruk learn` / `venruk organization` render the learning summary.

==============================================================================

# 8. Module Responsibilities

| Module | Responsibility | Reuse or New |
|---|---|---|
| `outcome_runtime.py` | Event subscription + OutcomeRecord normalization | NEW (thin) |
| `memory_update.py` | Outcome → ENG-0004/0109 write path | REUSE `memory_store`, `fingerprint`; NEW binding |
| `learning_runtime.py` | Orchestrate learning run in a session | REUSE `learning.fabric.LearningFabric`; NEW session wrapper |
| `patterns.py` | Pattern discovery facade | REUSE `learning.engines.PatternEngine`, `fleet_pattern_aggregator` |
| `recommendation_validation.py` | Outcome ↔ recommendation matching | REUSE `learning.feedback.RecommendationFeedbackEngine`; NEW matcher |
| `prediction_validation.py` | Forecast backtesting | NEW (no equivalent exists — audit) |
| `calibration.py` | Confidence calibration model | NEW (no equivalent exists — audit) |
| `wisdom.py` | WisdomService + lesson thresholds | NEW (Gen10-prep, product layer — NOT ENG-09xx) |
| `evolution.py` | Repository evolution binding | REUSE `intelligence/evolution/engine.py` (flag-gated) |
| `seed_ingest.py` | PR-learning dataset ingestion | NEW (reads `pr_issue_learning_dataset.json`) |
| `facade.py` | Product facade + registry entry | NEW |

==============================================================================

# 9. Repository Mapping (evidence — reuse before build)

| Existing module | Role in OLP | Status today |
|---|---|---|
| `src/venruk/learning/fabric.py` (`LearningFabric`) | Learning Runtime core | implemented (Gen3, unwired to coordinators) |
| `src/venruk/learning/engines.py` (Pattern/Outcome/HistoricalSearch) | Patterns, outcomes, history | implemented (in-memory) |
| `src/venruk/learning/feedback.py` (`RecommendationFeedbackEngine`) | Recommendation validation | partial (unwired to ENG-0209) |
| `src/venruk/learning/timeline.py` (`TimelineIndex`) | Historical learning | partial |
| `src/venruk/learning/evidence.py` (`EvidenceGraph` GA-9) | Learning traceability | implemented |
| `src/venruk/learning/snapshot.py` | Org snapshots | implemented |
| `src/venruk/intelligence/memory_store.py` (ENG-0004) | Canonical memory | partial |
| `src/venruk/intelligence/fingerprint.py` (ENG-0109) | Repo similarity | partial |
| `src/venruk/intelligence/fleet_pattern_aggregator.py` | Cross-repo patterns | partial |
| `src/venruk/intelligence/evolution/engine.py` | Repository evolution | implemented (flag-gated) |
| `src/venruk/platform/feedback.py` (`FindingFeedback`) | FP/accept signals | stub — wire, don't duplicate |
| `src/venruk/experience/decision_actions.py` (ENG-0305) | Accept/reject source | partial |
| `src/venruk/reasoning/prediction_engine.py` (ENG-0207) | Validation target | partial (no backtest) |
| `src/venruk/reasoning/recommendation_engine.py` (ENG-0209) | Validation target | partial (no feedback) |
| `docs/engineering/pr_issue_learning_dataset.json` | Seed corpus | live (17+ entries, playbooks) |
| `.github/workflows/venruk-learning-snapshot.yml` | Scheduled learning pattern | exists — extend |

==============================================================================

# 10. Required Reuse (mandatory)

1. `LearningFabric` is the ONLY learning orchestrator — no second engine.
2. ENG-0004 `EngineeringMemoryStore` is the ONLY long-term memory — the
   audit's "three memory stores" problem must NOT gain a fourth.
3. Patterns via Gen3 `PatternEngine` + `FleetPatternAggregator` only.
4. Recommendation feedback via `RecommendationFeedbackEngine` (extend it).
5. Learning traceability via GA-9 `learning.evidence.EvidenceGraph`.
6. Decision accept/reject signals via ENG-0305 decision actions +
   `platform.feedback.FindingFeedback` (finally wired).
7. Repository evolution via `intelligence/evolution` — no new evolution code.
8. Wisdom stays in the PRODUCT layer. ENG-0900–0907 remain `missing`.

==============================================================================

# 11. New Modules (only where no equivalent exists)

| New module | Justification (audit-verified absence) |
|---|---|
| `product/learning/prediction_validation.py` | "Prediction validation loop — Missing" (audit) |
| `product/learning/calibration.py` | Confidence calibration absent; strategy requires it |
| `product/learning/wisdom.py` | Engineering Wisdom is doc-only (Gen10 forward refs) |
| `product/learning/outcome_runtime.py` | No outcome event consumer exists |
| `product/learning/seed_ingest.py` | Dataset designated seed corpus with no ingester |

==============================================================================

# 12. Package Structure

```
src/venruk/product/learning/
    __init__.py
    facade.py                     # OrganizationLearningService
    models.py                     # DTOs (below)
    outcome_runtime.py            # OutcomeRuntime (event subscriber)
    memory_update.py              # MemoryUpdateService
    learning_runtime.py           # LearningRuntime (session wrapper over fabric)
    patterns.py                   # PatternDiscoveryService
    recommendation_validation.py  # RecommendationValidator
    prediction_validation.py      # PredictionValidator
    calibration.py                # ConfidenceCalibrator + CalibrationModel
    wisdom.py                     # WisdomService
    evolution.py                  # RepositoryEvolutionService
    seed_ingest.py                # SeedCorpusIngestor

src/venruk/dashboard/routes/learning_routes.py   # /v1/api/product/learning/*
src/venruk/cli/commands/learn.py                 # venruk learn / venruk organization
tests/unit/product/learning/
tests/architecture/test_learning_import_law.py
```

==============================================================================

# 13. API Contracts

| Method | Route | Purpose |
|---|---|---|
| POST | `/v1/api/product/learning/outcomes` | Ingest outcome (non-event sources) |
| GET | `/v1/api/product/learning/outcomes` | Outcome history (org-scoped) |
| POST | `/v1/api/product/learning/run` | Trigger learning run |
| GET | `/v1/api/product/learning/patterns` | Discovered Organization Patterns |
| GET | `/v1/api/product/learning/validation` | Recommendation/prediction accuracy |
| GET | `/v1/api/product/learning/calibration` | Current CalibrationModel |
| GET | `/v1/api/product/learning/wisdom` | WisdomEntry lessons |
| GET | `/v1/api/product/learning/summary` | `venruk learn` payload |
| GET | `/v1/api/product/learning/organization` | `venruk organization` payload |

CLI: `venruk learn` · `venruk organization` (per strategy UX examples).

==============================================================================

# 14. Events

Consumed: `execution.outcome.recorded` · `knowledge.blueprint.published` ·
`knowledge.report.published` · decision-action events · CI gate results.

Emitted:

| Event | Payload core |
|---|---|
| `learning.outcome.ingested` | outcome_id, source, repo, org |
| `learning.run.completed` | run_id, outcomes_n, patterns_new, lessons_new |
| `learning.pattern.discovered` | pattern_id, kind, support_n, confidence |
| `learning.recommendation.validated` | recommendation_ref, verdict, confidence_delta |
| `learning.prediction.validated` | prediction_ref, accuracy, class |
| `learning.calibration.updated` | model_version, strategy_class, sample_n |
| `learning.lesson.recorded` | lesson_id, statement, evidence_n  → consumed by P13 |

==============================================================================

# 15. DTOs

```
OutcomeRecord             outcome-record/1.0
  outcome_id, source, execution_ref, repository, commit, branch,
  engineer, organization, issue_type, root_cause_ref, fix_strategy,
  validation_results{}, confidence_predicted, final_outcome,
  learning_metadata{}, recorded_at

OrganizationPattern       organization-pattern/1.0
  pattern_id, kind, statement, support_outcome_ids[], first_seen,
  last_seen, confidence, evidence_refs[]

ValidationVerdict         validation-verdict/1.0
  target_kind (recommendation|prediction), target_ref, verdict,
  regression, confidence_predicted, confidence_actual, evaluated_at

CalibrationModel          calibration-model/1.0
  model_version, strategy_class, sample_n, curve_points[],
  reliability_score, fitted_at

WisdomEntry               wisdom-entry/1.0
  lesson_id, statement, category, supporting_outcomes_n,
  evidence_refs[], confidence, org_scope, status (active|retired),
  created_at, last_validated_at

LearningRunSummary        learning-run-summary/1.0
  run_id, session_id, window, outcomes_processed, patterns{new,updated},
  validations{accepted,rejected,regressions}, calibration_updates_n,
  lessons{new,retired}, memory_growth
```

All registered with Contract Plane descriptors.

==============================================================================

# 16. State Model

```
OutcomeRecord:  ingested → memorized → analyzed
Pattern:        candidate → confirmed (support ≥ threshold) → retired
WisdomEntry:    proposed → active (validated) → retired (contradicted)
CalibrationModel: fitted → active → superseded
Learning run:   scheduled → running → completed | failed
```

Wisdom entries can be RETIRED by contradicting evidence — wisdom is
falsifiable, never dogma.

==============================================================================

# 17. Engineering Session Flow

Learning runs execute inside an Engineering Session (kind `learning_run`,
program 12 session runtime reused): window pinned, all reads against
snapshots, run summary recorded as the session outcome. Individual outcome
INGESTION is event-driven and sessionless (append-only, cheap); ANALYSIS is
always session-scoped for traceability.

==============================================================================

# 18. Failure Handling

| Failure | Handling |
|---|---|
| Malformed outcome event | Dead-letter JSONL + event; never blocks spine |
| Learning run failure | Session failed; memory unchanged past last durable write; rerun idempotent (run_id dedupe) |
| Insufficient samples for calibration | Model NOT updated; previous model stays active; flagged in summary |
| Contradictory lesson evidence | Lesson auto-retired + `learning.lesson.recorded` (status retired) |
| Seed corpus schema drift | Ingest validates against `venruk-pr-issue-learning/1.0`; skips + reports invalid entries |
| Memory store unavailable | Ingestion buffers to local JSONL; replay on recovery |

Learning MUST degrade gracefully: absence of learning never blocks
execution or publishing.

==============================================================================

# 19. Observability

- `learning_stage_*` structured logs per run stage.
- Metrics (ENG-0112): outcomes/day, memory growth, pattern count,
  recommendation acceptance rate, confidence reliability (Brier-style
  score), lesson count, calibration sample coverage.
- GA-9 EvidenceGraph chains every lesson to its supporting outcomes.
- Audit (ENG-0807): lesson activation/retirement records.

==============================================================================

# 20. Security

- All learning data org-scoped (ENG-0801 + tenant routing).
- Cross-repo patterns only via `FleetPatternAggregator` anonymization —
  no raw finding content leaves repo scope.
- Engineer identity in outcomes pseudonymized at rest where org policy
  requires (ENG-0805).
- No secrets/customer data in any learning store (existing store policy;
  mirrors PR-learning registry rule).

==============================================================================

# 21. Configuration

```yaml
product:
  learning:
    run_schedule: "0 5 * * *"
    pattern_support_threshold: 3
    lesson_confidence_floor: 0.75
    calibration_min_samples: 20
    outcome_window_days: 90
    seed_corpus: docs/engineering/pr_issue_learning_dataset.json
```

==============================================================================

# 22. Feature Flags

| Flag | Gates |
|---|---|
| `product.learning` | Whole program |
| `product.learning.calibration` | Calibration feedback into P12 confidence |
| `product.learning.wisdom` | Lesson distillation + reasoning enrichment |
| `intelligence_evolution` | Repository evolution binding (existing flag, reused) |

==============================================================================

# 23. Testing Strategy

| Layer | Tests |
|---|---|
| Unit | Outcome normalization, pattern thresholds, calibration math, lesson lifecycle (incl. retirement) |
| Contract | DTO versions in contract-plane drift guard |
| Integration | Synthetic outcome stream → patterns + calibration + lessons; seed corpus ingestion end-to-end |
| Architecture | Import law; single-memory-store assertion; ENG-09xx still `missing` in catalog (explicit Gen10 guard test) |
| Loop | P12 mock outcome → calibration update → P12 confidence changes (closed-loop test) |
| Regression | Full gate green; Gen3 learning tests untouched |

Gates: `test_learning_phase_l<N>_green.py`.
Explicit guard: `test_gen10_not_implemented_guard.py` asserts all
ENG-0900–0907 remain `missing` in `eng_capability_catalog.py`.

==============================================================================

# 24. Migration Strategy

1. Gen3 `learning/` public API unchanged; OLP wraps, never forks.
2. `venruk-learning-snapshot.yml` workflow extended to invoke
   `venruk learn` (additive).
3. Seed corpus ingested once, idempotently (entry IDs as dedupe keys);
   the JSON file remains the human-facing registry — no format change.
4. `FindingFeedback` (stub) gains its first production caller; JSONL
   format preserved.
5. No breaking data migration; all stores additive.

==============================================================================

# 25. Implementation Phases

| Phase | Name | Content |
|---|---|---|
| L1 | Outcome spine | outcome_runtime, models, memory_update, seed_ingest, facade, flags |
| L2 | Learning runs | learning_runtime session wrapper, patterns facade, `venruk learn` |
| L3 | Validation | recommendation_validation + prediction_validation |
| L4 | Calibration | calibration model + P12 confidence integration |
| L5 | Wisdom | wisdom service, lesson lifecycle, reasoning enrichment, `venruk organization` |
| L6 | Publishing + Gen10 prep | lessons → P13 Knowledge Objects; Gen10 readiness report; hardening |

==============================================================================

# 26. Sprint Plan

| Sprint | Phases | Exit gate |
|---|---|---|
| OL-1 | L1 | `_l1_green` (outcomes + seed corpus in memory) |
| OL-2 | L2 | `_l2_green` (patterns from synthetic stream) |
| OL-3 | L3 | `_l3_green` (both validation loops closed) |
| OL-4 | L4 | `_l4_green` + closed-loop test — **release: Calibrated Confidence** |
| OL-5 | L5 | `_l5_green` (lessons live, falsifiable) |
| OL-6 | L6 | `_l6_green`, Gen10 guard test, sign-off — **release: Organization Learning** |

==============================================================================

# 27. Acceptance Criteria

- [ ] 100% of P12 outcomes ingested into Engineering Memory
- [ ] Recommendation AND prediction validation loops closed (audit gaps resolved)
- [ ] Calibration measurably improves P12 confidence accuracy on dogfood data
- [ ] Wisdom entries evidence-backed, falsifiable, org-scoped
- [ ] Seed corpus (PR-learning dataset) ingested and queryable
- [ ] Single memory store preserved (asserted); LearningFabric sole orchestrator
- [ ] ENG-0900–0907 all still `missing` (Gen10 guard test green)
- [ ] Full test gate + import law green

==============================================================================

# 28. Exit Criteria

Program complete when: L1–L6 shipped behind flags, one quarter of dogfood
outcomes processed, confidence reliability improving quarter-over-quarter,
lessons consumed by both Reasoning and Knowledge Publishing, and
`LEARNING_PROGRAM_SIGNOFF.md` published — including the **Gen10 readiness
report** (evidence volume, calibration reliability, wisdom coverage) that
the Gen10 program charter will consume.

==============================================================================

# 29. Success Metrics

Recommendation acceptance rate · Confidence accuracy / reliability score ·
Repeated-issue reduction · Regression reduction · Engineering Memory
growth · Pattern discovery precision · Learning velocity (outcome→lesson
latency) · Wisdom quality (retirement rate low, citation rate high) ·
Developer time saved.

==============================================================================

# Final Validation

✓ VPAS unchanged — wiring depth only, no catalog promotion
✓ Product Strategy preserved — learning lifecycle §137–180 implemented 1:1
✓ Repository modules reused — entire Gen3 `learning/` package is the core (§9)
✓ ENG-* reuse — ENG-0004/0109/0207/0209/0305 + fabric, none created
✓ No duplicate runtimes — one memory store, one learning orchestrator (§10)
✓ Build order respected — consumes P12 outcomes AND P13 publications
✓ Product Primitives used verbatim (Outcome, Memory, Learning Event, Pattern, Wisdom)
✓ Gen10 NOT implemented — guard test enforces ENG-09xx remain missing
✓ Gen10 PREPARED — readiness report + evidence corpus are explicit exits

==============================================================================

END
