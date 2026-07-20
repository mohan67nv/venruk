# Venruk — Complete Product Setup & Commands Guide

Version: 1.0  
Date: 2026-07-11  
Branch: `dev`  
Audience: engineers, platform operators, and product evaluators

This guide is the **single step-by-step reference** for installing Venruk, running the platform, using every product program (PC-01 through PC-08), and exporting artifacts.

---

## Table of contents

1. [What Venruk is](#1-what-venruk-is)
2. [Prerequisites](#2-prerequisites)
3. [Installation](#3-installation)
4. [First-time project setup](#4-first-time-project-setup)
5. [Day-1 workflow (scan → dashboard → report → watch)](#5-day-1-workflow-scan--dashboard--report--watch)
6. [Product programs (step by step)](#6-product-programs-step-by-step)
7. [Export & publish commands](#7-export--publish-commands)
8. [CI/CD gates](#8-cicd-gates)
9. [HTTP API (`/v1/api`)](#9-http-api-v1api)
10. [Feature flags](#10-feature-flags)
11. [Data layout (`.venruk/`)](#11-data-layout-venruk)
12. [Development & validation](#12-development--validation)
13. [Recommended team workflows](#13-recommended-team-workflows)
14. [Quick reference cheat sheet](#14-quick-reference-cheat-sheet)

---

## 1. What Venruk is

Venruk is a **CTO-in-a-Box** platform: unified scanning, engineering intelligence, assisted execution, knowledge publishing, and organization learning.

| Layer | Purpose |
|---|---|
| **Platform (VPAS)** | Scanners, intelligence, reasoning, workspace, persistence |
| **Product (PC-*)** | User-facing programs built on VPAS (identity, execution, knowledge, learning) |
| **Presentation** | CLI, dashboard (Face), API (`/v1/api`), exports |

Product capabilities are registered in `src/venruk/product/registry.py` (PC-01 … PC-08 + DDE).

---

## 2. Prerequisites

| Requirement | Notes |
|---|---|
| **Python** | 3.12+ (3.14 supported in dev) |
| **uv** | Recommended package manager (`curl -LsSf https://astral.sh/uv/install.sh \| sh`) |
| **Git** | For PR gates, history scanning |
| **Optional AI keys** | `DEEPSEEK_API_KEY`, `GLM_API_KEY`, or local **Ollama** at `http://localhost:11434` |

---

## 3. Installation

### Option A — Install script (recommended)

```bash
./install.sh
source ~/.bashrc   # or restart shell
venruk version
```

### Option B — Developer install (from source)

```bash
cd /path/to/venruk
make dev          # uv sync + editable install with dev extras
# or
uv pip install -e ".[dev]"
```

### Option C — Production install

```bash
make install      # uv pip install -e .
```

### Verify

```bash
venruk version
venruk info .     # plugins + project root
```

---

## 4. First-time project setup

Run these steps **once per repository**.

### Step 1 — Initialize configuration

```bash
cd /path/to/your/repo
venruk init
```

Creates `.venruk.yml` (or uses defaults).

### Step 2 — Review configuration

```bash
venruk config view
```

### Step 3 — Baseline scan

```bash
venruk scan .
```

### Step 4 — (Optional) Enable product sub-features

Most product programs are **ON by default**. Advanced sub-features default **OFF** (see [Feature flags](#10-feature-flags)).

```bash
# Example: enable calibrated confidence + wisdom lessons
export VENRUK_PRODUCT_LEARNING_CALIBRATION=true
export VENRUK_PRODUCT_LEARNING_WISDOM=true
export VENRUK_PRODUCT_KNOWLEDGE_SYNC=true
```

---

## 5. Day-1 workflow (scan → dashboard → report → watch)

### Step 1 — Scan

```bash
# Full scan
venruk scan --all .

# Security-focused
venruk scan --secrets --deps .

# Export SARIF for GitHub Code Scanning
venruk scan . --format sarif --output results.sarif

# Export HTML report
venruk scan . --format html --output venruk_report.html
```

**Scan output formats:** `console`, `json`, `sarif`, `html`, `markdown`

### Step 2 — Dashboard

```bash
venruk dashboard start
# default: http://127.0.0.1:8000
```

Run at least one scan before opening the dashboard so data is populated.

### Step 3 — Face scan report (alternative export path)

```bash
venruk report generate --format html --output venruk_report
# formats: json, markdown, html, terminal, pdf
```

### Step 4 — Ask AI about findings

```bash
venruk ask "What are the top security risks?"
venruk ask "Are we SOC2 compliant?" --compliance
```

### Step 5 — Watch mode (continuous)

Yes — **`venruk watch` exists** and is registered in the CLI (`src/venruk/cli/commands/watch.py`).

**What it does:** Continuous watch mode (Y36 Continuous Intelligence). It monitors the project directory with `watchdog`, and on each file save it:

1. Runs an **incremental scan** via `ContinuousIntelligenceEngine` (5s SLO target)
2. Runs a **full scan** and prints scores, findings, and summary to the terminal

Ignored paths: `.git/`, `__pycache__/`, `node_modules/`, `.venv/` (2-second debounce between scans).

**Usage:**

```bash
# Watch current directory (default)
venruk watch

# Watch a specific project
venruk watch /path/to/repo

# Only show findings introduced since a git ref
venruk watch --since HEAD

# Expose SSE live-status endpoint
venruk watch --port 8000

# Verbose logging
venruk watch -v
```

Stop with **Ctrl+C**.

---

## 6. Product programs (step by step)

Each program maps to a **Product Capability (PC-*)** and has CLI + API surfaces.

---

### PC-01 — Engineering Identity

**Flag:** `product.identity` (default ON)

```bash
venruk product identity .
```

Shows repository identity level, grade, health score, achievements.

---

### PC-02 — Engineering Voice (Narrative)

**Flag:** `product.voice` (default ON)

```bash
venruk product story . --tone professional
```

Generates engineering narrative from scan/intelligence data.

---

### DDE — Developer Delight Engine

**Flag:** `product.delight` (default ON)

```bash
venruk product roast .
venruk product compliment .
venruk product wrapped .
venruk product celebrate .
```

Guardrails block harmful content (people never targeted).

---

### PC-03 — AI Fix Agent

**Flag:** `product.fix_agent` (default ON)

```bash
# Generate validated patch for a finding
venruk fix <finding-id> .
```

Runs 4-level validation pipeline before suggesting apply.

---

### PC-04 — Engineering Copilot

**Flag:** `product.copilot` (default ON)

```bash
venruk copilot
```

Interactive engineering copilot session.

---

### PC-06 — Engineering Execution Program (EEP)

**Flag:** `product.execution` (default ON)  
**Sub-flags:** `product.execution.auto_apply`, `product.execution.ci_recovery` (default OFF)

#### Step 1 — Assisted execution run

```bash
venruk execute .
venruk execute . --auto    # use ModelRouter for patches
```

Pipeline: open session → diagnose → plan → generate patch candidates.

#### Step 2 — CI recovery (when enabled)

```bash
export VENRUK_PRODUCT_EXECUTION_CI_RECOVERY=true
venruk recover <session-or-pr-context> .
```

#### Step 3 — PR gate integration

```bash
venruk review-pr .          # strict PR scan
venruk release-check .      # release gate (grade A/A+, 0 security)
```

Outcomes from execution feed Organization Learning (PC-08) automatically.

---

### PC-07 — Engineering Knowledge Publishing (EKPP)

**Flag:** `product.knowledge` (default ON)  
**Sub-flags:** `sync`, `external_targets`, `due_diligence` (default OFF)

#### Step 1 — Generate knowledge objects (implicit in blueprint/report)

Knowledge objects are created when you generate blueprints or reports.

#### Step 2 — Blueprint

```bash
venruk blueprint architecture .
# kinds: architecture, security, dependency, deployment, migration
```

#### Step 3 — Report

```bash
venruk report cto .
# kinds: engineering, cto, executive, technical_debt, due_diligence
```

#### Step 4 — Engineering Passport

```bash
venruk passport .
```

#### Step 5 — Publish (export)

```bash
# After generating a blueprint/report/passport, publish by ID:
venruk publish blueprint <blueprint-id> . --targets markdown,html
venruk publish report <report-id> . --targets markdown,html,pdf
venruk publish passport <repo-id> . --targets markdown,html
```

#### Step 6 — Living documentation sync

```bash
export VENRUK_PRODUCT_KNOWLEDGE_SYNC=true
venruk sync . --force
```

Refreshes **only stale** knowledge objects.

#### Step 7 — Onboarding pack (all-in-one)

```bash
venruk onboard .
```

Runs: passport → blueprint → report → publish (step sequence).

#### Step 8 — Due diligence pack

```bash
export VENRUK_PRODUCT_KNOWLEDGE_DUE_DILIGENCE=true
venruk due-diligence .
```

---

### PC-08 — Organization Learning Program (OLP)

**Flag:** `product.learning` (default ON)  
**Sub-flags:** `product.learning.calibration`, `product.learning.wisdom` (default OFF)

#### Step 1 — Seed historical learning data (one-time)

```bash
curl -X POST http://127.0.0.1:8000/v1/api/product/learning/seed \
  -H "Content-Type: application/json" \
  -d '{"force": false}'
```

Or ingest outcomes via API/execution events.

#### Step 2 — Run learning

```bash
venruk learn . --org default --window 90
```

Discovers patterns, validates recommendations/predictions, optionally calibrates confidence and distills wisdom.

#### Step 3 — Organization summary

```bash
venruk organization . --org default
```

Shows common problems, trends, and engineering wisdom.

#### Step 4 — Enable advanced learning (optional)

```bash
export VENRUK_PRODUCT_LEARNING_CALIBRATION=true   # feeds P12 confidence
export VENRUK_PRODUCT_LEARNING_WISDOM=true        # distills lessons → P13
venruk learn . --org default
venruk organization . --org default
```

#### Step 5 — Gen10 readiness check

```bash
curl http://127.0.0.1:8000/v1/api/product/learning/readiness
```

---

### PC-05 — Enterprise (fleet, SaaS, compliance)

**Flag:** `product.enterprise` (default ON)

```bash
venruk fleet register <repo> .
venruk fleet list .
venruk saas provision <tenant> .
venruk compliance export . -o compliance-evidence.json
```

---

### Gen3 Learning (platform, not OLP)

Separate from PC-08 product learning:

```bash
venruk learning snapshot --org-id default
venruk learning propose-recommendations --org-id default
venruk learning trends --org-id default
```

---

## 7. Export & publish commands

### Scan exports

| Command | Format | Output |
|---|---|---|
| `venruk scan . -f sarif -o out.sarif` | SARIF | CI / GitHub Code Scanning |
| `venruk scan . -f json -o out.json` | JSON | Machine-readable findings |
| `venruk scan . -f html -o out.html` | HTML | Human-readable report |
| `venruk scan . -f markdown -o out.md` | Markdown | Docs / wikis |

### Face report exports

```bash
venruk report generate -f html -o report
venruk report generate -f json -o report
venruk report generate -f markdown -o report
venruk report generate -f pdf -o report      # when PDF renderer available
```

### Knowledge publishing exports (EKPP)

| Target | Flag required | CLI example |
|---|---|---|
| `markdown` | — | `venruk publish report <id> . -t markdown` |
| `html` | — | `venruk publish blueprint <id> . -t html` |
| `pdf` | — | `venruk publish report <id> . -t pdf` |
| `json` | — | `venruk publish passport <id> . -t json` |
| `slack` | `product.knowledge.external_targets` | `venruk publish report <id> . -t slack` |
| `teams` | `product.knowledge.external_targets` | `venruk publish report <id> . -t teams` |
| `wallboard` | `product.knowledge.external_targets` | `venruk publish report <id> . -t wallboard` |

Published files land under `.venruk/knowledge/artifacts/`.

### Trust & compliance exports

```bash
# Signed intelligence bundle (auditors)
venruk trust export-bundle . -o bundle.json

# SOC2/ISO evidence package
venruk compliance export . -o compliance.json

# Audit log
venruk trust audit-log .
```

### Other exports

```bash
venruk sbom generate .          # Software Bill of Materials
venruk graph .                  # Project dependency graph (JSON)
venruk merge-graphs a.json b.json   # Organization graph
venruk ingest <external-report>     # Import third-party security reports
```

---

## 8. CI/CD gates

| Command | When to use | Pass criteria |
|---|---|---|
| `venruk review-pr .` | Every PR | No new critical/high findings |
| `venruk review-pr . --ai` | PR with AI commentary | Same + AI review output |
| `venruk release-check .` | Pre-release | Grade A/A+, zero security findings |
| `make check` | Contributor PR CI | Lint, types, gate tests, scanner benchmark |

GitHub Actions example:

```yaml
- name: Venruk PR gate
  run: venruk review-pr . --ai
```

---

## 9. HTTP API (`/v1/api`)

Start the API server:

```bash
venruk dashboard start --port 8000
```

### Execution (PC-06)

| Method | Route |
|---|---|
| POST | `/v1/api/product/execution/sessions` |
| GET | `/v1/api/product/execution/sessions/{id}` |
| POST | `/v1/api/product/execution/sessions/{id}/plan` |
| POST | `/v1/api/product/execution/sessions/{id}/patches` |
| POST | `/v1/api/product/execution/patches/{id}/validate` |
| POST | `/v1/api/product/execution/patches/{id}/apply` |
| POST | `/v1/api/product/execution/sessions/{id}/ci-recover` |

### Knowledge (PC-07)

| Method | Route |
|---|---|
| POST | `/v1/api/product/knowledge/objects/generate` |
| GET | `/v1/api/product/knowledge/objects` |
| POST | `/v1/api/product/knowledge/blueprints` |
| POST | `/v1/api/product/knowledge/reports` |
| GET | `/v1/api/product/knowledge/passport` |
| POST | `/v1/api/product/knowledge/publish` |
| POST | `/v1/api/product/knowledge/sync` |
| POST | `/v1/api/product/knowledge/onboard` |
| POST | `/v1/api/product/knowledge/due-diligence` |
| POST | `/v1/api/product/knowledge/compliance` |
| GET | `/v1/api/product/knowledge/coverage` |

### Learning (PC-08)

| Method | Route |
|---|---|
| POST | `/v1/api/product/learning/outcomes` |
| GET | `/v1/api/product/learning/outcomes` |
| POST | `/v1/api/product/learning/seed` |
| POST | `/v1/api/product/learning/run` |
| GET | `/v1/api/product/learning/patterns` |
| GET | `/v1/api/product/learning/validation` |
| GET | `/v1/api/product/learning/calibration` |
| GET | `/v1/api/product/learning/wisdom` |
| GET | `/v1/api/product/learning/summary` |
| GET | `/v1/api/product/learning/organization` |
| GET | `/v1/api/product/learning/readiness` |
| GET | `/v1/api/product/learning/coverage` |

---

## 10. Feature flags

Set via environment: `VENRUK_PRODUCT_<NAME>=true|false`

| Flag | Default | Program |
|---|---|---|
| `product.identity` | ON | PC-01 |
| `product.voice` | ON | PC-02 |
| `product.copilot` | ON | PC-04 |
| `product.fix_agent` | ON | PC-03 |
| `product.enterprise` | ON | PC-05 |
| `product.delight` | ON | DDE |
| `product.execution` | ON | PC-06 |
| `product.execution.auto_apply` | **OFF** | EEP trusted auto-fix |
| `product.execution.ci_recovery` | **OFF** | EEP CI recovery loop |
| `product.knowledge` | ON | PC-07 |
| `product.knowledge.sync` | **OFF** | Living docs sync |
| `product.knowledge.external_targets` | **OFF** | Slack/Teams/wallboard |
| `product.knowledge.due_diligence` | **OFF** | Investor DD pack |
| `product.learning` | ON | PC-08 |
| `product.learning.calibration` | **OFF** | Confidence calibration → EEP |
| `product.learning.wisdom` | **OFF** | Lesson distillation |

Env var examples:

```bash
export VENRUK_PRODUCT_EXECUTION_AUTO_APPLY=true
export VENRUK_PRODUCT_LEARNING_WISDOM=true
export VENRUK_PRODUCT_KNOWLEDGE_EXTERNAL_TARGETS=true
```

---

## 11. Data layout (`.venruk/`)

| Path | Contents |
|---|---|
| `.venruk.yml` | Project configuration |
| `.venruk/cache.json` | Incremental scan cache |
| `.venruk/store/` | Scan results, audit log, engineering memory |
| `.venruk/learning/` | OLP outcomes, patterns, wisdom, calibration |
| `.venruk/knowledge/` | Knowledge objects, blueprints, reports, exports |
| `.venruk/store/engineering_memory.jsonl` | Canonical ENG-0004 memory (single store) |

---

## 12. Development & validation

```bash
make test              # full test suite
make test-gate         # progressive gate tests
make check             # PR CI gate (lint, types, gate tests, benchmark)
make validate-pr-learning   # PR issue learning dataset
make scan              # dogfood scan on venruk itself
make tech-debt-dashboard    # regenerate engineering dashboard
```

Program sign-off docs:

- `docs/PRODUCT_STRATEGY/IMPLEMENTATION/EXECUTION_PROGRAM_SIGNOFF.md`
- `docs/PRODUCT_STRATEGY/IMPLEMENTATION/KNOWLEDGE_PROGRAM_SIGNOFF.md`
- `docs/PRODUCT_STRATEGY/IMPLEMENTATION/LEARNING_PROGRAM_SIGNOFF.md`

---

## 13. Recommended team workflows

### Solo developer — first hour

```bash
venruk init && venruk scan --all .
venruk dashboard start
venruk product identity .
venruk blueprint architecture .
venruk report cto .
```

### Team — weekly engineering review

```bash
venruk scan --all .
venruk learn . --org <your-org>
venruk organization . --org <your-org>
venruk onboard .
venruk publish report <report-id> . -t markdown,html
```

### Platform team — full product stack

```bash
# Enable advanced flags
export VENRUK_PRODUCT_LEARNING_CALIBRATION=true
export VENRUK_PRODUCT_LEARNING_WISDOM=true
export VENRUK_PRODUCT_KNOWLEDGE_SYNC=true
export VENRUK_PRODUCT_EXECUTION_CI_RECOVERY=true

# Run pipeline
venruk scan --all .
venruk execute .
venruk learn . --org default
venruk sync . --force
venruk onboard .
curl http://127.0.0.1:8000/v1/api/product/learning/readiness
```

### CI/CD — minimum viable gate

```bash
venruk review-pr . && venruk release-check .
```

---

## 14. Quick reference cheat sheet

### Setup

```bash
make dev && venruk init && venruk scan .
```

### Core

```bash
venruk scan .                    # audit
venruk watch .                   # continuous watch on file save
venruk dashboard start           # UI + API
venruk ask "..."                 # AI Q&A
venruk review-pr .               # CI gate
```

### Product

```bash
venruk product identity .        # PC-01
venruk product story .           # PC-02
venruk fix <id> .                # PC-03
venruk copilot                   # PC-04
venruk execute .                 # PC-06
venruk blueprint architecture .  # PC-07
venruk passport .                # PC-07
venruk publish report <id> .     # PC-07 export
venruk onboard .                 # PC-07 pack
venruk learn .                   # PC-08
venruk organization .            # PC-08
```

### Export

```bash
venruk scan . -f sarif -o out.sarif
venruk report generate -f html -o report
venruk publish report <id> . -t markdown,html,pdf
venruk trust export-bundle . -o bundle.json
venruk compliance export . -o compliance.json
```

### Intelligence & platform

```bash
venruk intelligence run .
venruk fleet list .
venruk learning snapshot .
venruk mcp serve
venruk worker run
```

---

## Related documentation

| Document | Topic |
|---|---|
| [README.md](../README.md) | Project overview |
| [getting-started.md](getting-started.md) | Scanner-focused intro |
| [enterprise.md](enterprise.md) | Enterprise & CI/CD |
| [architecture.md](architecture.md) | System design |
| [PRODUCT_STRATEGY/IMPLEMENTATION/](PRODUCT_STRATEGY/IMPLEMENTATION/) | Program specs & sign-offs |

---

*Generated from the `dev` branch codebase. Run `venruk --help` for the live command list.*
