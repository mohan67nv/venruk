# PQP-6 Multi-Model Review Execution

PQP-6 is the **Architecture Review Board**. It is separate from the automated `pqp_runner.py` pipeline.

---

## Top-down: what runs, in what order

```
┌─────────────────────────────────────────────────────────────────┐
│  YOU run one command:                                           │
│  .venv/bin/python .../run_pqp6.py run --version v3 --prepare-first │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  1. PREPARE (per category: architecture, infrastructure,       │
│     implementation, enterprise)                                 │
│     • collect_*.py runs pytest + artifact checks                │
│     • Writes evidence/ under results/v3/<category>/             │
│     • Copies prompt from promts_individual_models/              │
│     • Builds RUN_BRIEF.md = prompt + evidence context           │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. LLM API CALLS (automatic — llm_providers.py)                │
│     Per category, up to 3 models (ensemble):                    │
│       architecture    → gpt-5.5 (+ peers)                       │
│       infrastructure  → deepseek-v4-pro (+ peers)                 │
│       implementation  → claude-sonnet-4-6 (+ peers)             │
│       enterprise      → gemini-3.1-pro (+ peers)                │
│     If quota/unavailable → next in fallback_chain               │
│     Last resort → composer-2.5-fast (CURSOR_API_KEY)            │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. INGEST (automatic)                                          │
│     Each model response saved to:                               │
│     results/v3/<category>/models/<model-slug>/<REVIEW>.md      │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  4. VALIDATE — checks min models per category exist             │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  5. AGGREGATE — averages scores, promotes best review           │
│     → results/v3/ARCHITECTURE_REVIEW.md (etc.)                  │
│     → results/v3/aggregated/SUMMARY.json                        │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  6. SYNTHESIZE-GAP — final actionable sprint plan               │
│     • Reads all 4 promoted reviews + scores                     │
│     • Uses Phase5/Phase6/Gen1-3 sprint plans as format refs   │
│     • gpt-5.5 synthesizes → PQP6_FINAL_GAP_SPRINT_PLAN.md       │
│     → results/v3/gap/PQP6_FINAL_GAP_SPRINT_PLAN.md              │
│     → docs/platform_qualification/PQP-6/PQP6_FINAL_GAP_SPRINT_PLAN.md │
└─────────────────────────────────────────────────────────────────┘
```

### What `pqp_runner.py pqp6` does (different script)

```bash
.venv/bin/python docs/platform_qualification/scripts/pqp_runner.py pqp6
```

This is **automated evidence only** — copies existing review MDs + boundary pytest. It does **not** call LLMs. Use `run_pqp6.py run` for the full review board.

---

## Quick start (automatic — recommended)

### 1. Set API keys in `.env`

```bash
OPENAI_API_KEY=sk-...          # gpt-5.5 (architecture)
ANTHROPIC_API_KEY=sk-ant-...   # claude-sonnet-4-6 (implementation)
DEEPSEEK_API_KEY=sk-...        # deepseek-v4-pro (infrastructure)
GEMINI_API_KEY=...             # gemini-3.1-pro (enterprise)
CURSOR_API_KEY=...             # composer-2.5-fast fallback (optional)
```

For Cursor fallback: `pip install cursor-sdk`

### 2. Run everything

```bash
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py run \
  --version v3 --prepare-first
```

### 3. Dry-run (no API calls)

```bash
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py run \
  --version v3 --dry-run --prepare-first
```

### 4. One category only

```bash
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py run \
  --category architecture --version v3 --prepare-first
```

---

## Model routing (`pqp6_models.json`)

| Category | Primary model | Role | Ensemble peers (2nd, 3rd) |
|---|---|---|---|
| `architecture` | gpt-5.5 | Architecture review | sonnet 4.6, deepseek v4 |
| `infrastructure` | deepseek-v4-pro | Infra / deploy | gpt-5.5, composer 2.5 |
| `implementation` | claude-sonnet-4-6 | Code quality | gpt-5.5, deepseek v4 |
| `enterprise` | gemini-3.1-pro | CTO / product | sonnet 4.6, gpt-5.5 |
| **gap synthesis** | gpt-5.5 | Final sprint plan | gemini 3.1, sonnet 4.6 |

**Fallback order** (when primary hits quota/limit): gpt-5.5 → sonnet 4.6 → deepseek → gemini → **composer 2.5 fast**.

Copy [pqp6_models.example.json](./pqp6_models.example.json) to customize routing.

---

## Manual workflow (paste into chat UI)

If you prefer not to use API keys:

```bash
# Step 1 — prepare bundles
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py prepare --version v3

# Step 2 — open each RUN_BRIEF.md in your model, save output

# Step 3 — ingest each review
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py ingest \
  --category architecture --model gpt-5.5 --version v3 \
  --review /path/to/ARCHITECTURE_REVIEW.md

# Step 4 — validate, aggregate & gap plan
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py validate --version v3 --min-models 1
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py aggregate --version v3
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py synthesize-gap --version v3
```

---

## Versioned results layout

```
PQP-6/results/v3/
  manifest.json
  architecture/
    bundle/
      RUN_BRIEF.md      ← fed to LLM (auto or manual)
      PROMPT.md
      CONTEXT.md
      evidence/
    models/
      gpt-5-5/
        ARCHITECTURE_REVIEW.md
        meta.json
      claude-sonnet-4-6/
        ARCHITECTURE_REVIEW.md
        meta.json
  infrastructure/
  implementation/
  enterprise/
  aggregated/
    SUMMARY.json
  gap/
    bundle/GAP_RUN_BRIEF.md
    PQP6_FINAL_GAP_SPRINT_PLAN.md   ← final sprint + issue-fix plan
    meta.json
  ARCHITECTURE_REVIEW.md   ← promoted best review (after aggregate)

# Canonical copy (after synthesize-gap):
docs/platform_qualification/PQP-6/PQP6_FINAL_GAP_SPRINT_PLAN.md
```

---

## Commands reference

| Command | What it does |
|---|---|
| `run --prepare-first` | Full pipeline: prepare → API → ingest → validate → aggregate → synthesize-gap |
| `synthesize-gap` | Build final GAP sprint plan from promoted reviews (gpt-5.5) |
| `synthesize-gap --build-only` | Build GAP_RUN_BRIEF.md without API call |
| `prepare` | Collect evidence + build RUN_BRIEF bundles only |
| `ingest` | Save a manually produced review markdown |
| `validate` | Check categories have enough model reviews |
| `aggregate` | Average scores, promote best review per category |
| `status` | List files in a version folder |

---

## Per-category collector scripts

| Script | Evidence collected |
|---|---|
| `collect_architecture.py` | Platform boundary + pipeline integration tests |
| `collect_infrastructure.py` | Docker/K8s/backup/JWT artifact checks |
| `collect_implementation.py` | Plugin, pipeline, enterprise module tests |
| `collect_enterprise.py` | Workflow e2e, capability inventory |
| `llm_providers.py` | OpenAI, Anthropic, DeepSeek, Gemini, Cursor SDK clients |
| `synthesize_gap.py` | Final GAP sprint plan synthesis from 4 reviews |
| `run_pqp6.py` | Orchestrator |
