# CodeCTO — Master Implementation Plan

> **CTO-in-a-Box**: A unified, lightweight, modular, developer-first code auditing platform.

---

## Table of Contents

1. [Competitive Analysis & Gap Analysis](#1-competitive-analysis--gap-analysis)
2. [Developer Pain Points](#2-developer-pain-points)
3. [CodeCTO Vision & Architecture](#3-codecto-vision--architecture)
4. [Project Structure](#4-project-structure)
5. [Development Phases & Roadmap](#5-development-phases--roadmap)
6. [Module Breakdown](#6-module-breakdown)
7. [Data Model & Database Schema](#7-data-model--database-schema)
8. [CLI Design](#8-cli-design)
9. [Plugin Architecture](#9-plugin-architecture)
10. [Scoring Engine](#10-scoring-engine)
11. [AI Feature Roadmap](#11-ai-feature-roadmap)
12. [Enterprise Roadmap](#12-enterprise-roadmap)
13. [Risks & Mitigations](#13-risks--mitigations)
14. [Monetization & Open-Source Strategy](#14-monetization--open-source-strategy)
15. [Verification Plan](#15-verification-plan)

---

## 1. Competitive Analysis & Gap Analysis

### Competitive Matrix

| Category | Tool | Strengths | Weaknesses | CodeCTO Opportunity |
|:---|:---|:---|:---|:---|
| **SAST** | SonarQube | 6,500+ rules, quality gates, tech debt | Slow (minutes), heavy Java plugins, expensive enterprise | Fast Python-native, unified CLI |
| | Semgrep | Fast pattern matching, YAML rules, dev-friendly | No code quality, limited deep data-flow | Combine speed + quality + security |
| | CodeQL | Deep semantic/data-flow analysis | Requires build, steep QL learning curve, resource-heavy | Simpler rule authoring, no build requirement |
| | Checkmarx/Veracode | Enterprise-grade, compliance | Very expensive ($100K+/yr), slow, high false positives | Open-source core, 10x cheaper enterprise |
| | DeepSource | Good autofix, modern UI | Limited language support, SaaS-only | Offline-first, broader language support |
| **Dependency** | Snyk | Auto-fix PRs, reachability analysis | $25+/dev/mo, vendor lock-in | Free core, same fix quality |
| | Trivy | All-in-one (SCA + IaC + secrets), free | No remediation, raw output, operational effort | Add remediation layer on top |
| | Grype | Excellent EPSS/KEV scoring | Narrow scope, no IaC/secrets | Broader scope with same precision |
| **Secrets** | TruffleHog | Live credential verification | Slower due to verification | Combine regex speed + selective verification |
| | Gitleaks | Blazing fast regex | No verification, high false positives | Add entropy + AI verification |
| | GitGuardian | Enterprise dashboard, public monitoring | Expensive per-developer licensing | Free core, affordable enterprise |
| **IaC** | Checkov | Broadest framework support, compliance mapping | Python-heavy, slow on large codebases | Incremental scanning, faster |
| | KICS | 1,500+ queries, highly extensible | Complex query language | Simpler YAML rules |
| | tfsec (→ Trivy) | Fast Terraform scanning | Absorbed into Trivy, narrow | Native multi-framework support |
| **Container** | Trivy | Swiss Army knife, K8s operator | Raw findings, no fix guidance | Add fix suggestions, Dockerfile rewriting |
| | Dockle | Dockerfile best practices | Limited scope | Integrate as a module |
| **Cloud** | Prowler | AWS-focused, CIS benchmarks | AWS-centric | Multi-cloud from day one |
| | ScoutSuite | Multi-cloud | Slow, limited active development | Faster, more active |
| **Compliance** | FOSSA | License compliance, SBOM | Expensive, SaaS-only | Free SBOM + license analysis |
| **Supply Chain** | Scorecards | Open-source project health | Only scores public repos | Extend to private repos |

### Critical Gap Analysis

| Gap | Who Has It | Who Doesn't | CodeCTO Fills It |
|:---|:---|:---|:---|
| **Unified CLI** covering SAST+SCA+Secrets+IaC+Quality | Nobody fully | All (each is a point solution) | ✅ Single `codecto` command |
| **Architecture analysis** (SOLID, coupling, god objects) | None | All | ✅ Native architecture scanner |
| **CTO Score** (unified risk metric) | None | All | ✅ Weighted multi-dimensional score |
| **AI remediation** with PR generation | Snyk (partial) | Most | ✅ AI-powered fix + PR engine |
| **Incremental scanning** (git diff-aware) | Semgrep (partial) | Most | ✅ First-class `--changed` mode |
| **Watch mode** (real-time feedback) | None in security | All | ✅ `codecto watch` |
| **Developer profiles** (dev/devops/security) | None | All | ✅ Profile-based scan bundling |
| **Offline-first** with optional cloud sync | DeepSource, Snyk | Both are SaaS-first | ✅ CLI-first, optional dashboard |

---

## 2. Developer Pain Points

Based on research across GitHub, Reddit, HackerNews, and security communities:

### Security Teams
| Pain Point | Severity | CodeCTO Solution |
|:---|:---|:---|
| False positive rates >40% | 🔴 Critical | AI-assisted triage, confidence scoring, reachability analysis |
| Slow scans blocking CI | 🔴 Critical | Incremental scanning, parallel execution, caching |
| Complex setup (weeks) | 🟡 High | Zero-config defaults, auto-detect language/framework |
| Poor prioritization | 🟡 High | EPSS, KEV, business context scoring |

### Developers
| Pain Point | Severity | CodeCTO Solution |
|:---|:---|:---|
| Tool fatigue (20+ scanners) | 🔴 Critical | One CLI, one config, one report |
| Context-switching between dashboards | 🔴 Critical | Unified terminal output + optional dashboard |
| Security tasks consume 20% of dev time | 🟡 High | Auto-fix, AI suggestions, PR generation |
| Different output formats per tool | 🟡 High | Standardized SARIF + custom JSON output |

### Management
| Pain Point | Severity | CodeCTO Solution |
|:---|:---|:---|
| No single risk metric | 🔴 Critical | CTO Score (0–100) with letter grades |
| Hard to understand reports | 🟡 High | Executive dashboards, trend charts |
| No team benchmarking | 🟡 High | Team vs team comparison |

### Platform Teams
| Pain Point | Severity | CodeCTO Solution |
|:---|:---|:---|
| Maintaining 10+ scanner integrations | 🔴 Critical | Single integration point |
| Different CI configs per tool | 🟡 High | One GitHub Action / GitLab CI template |
| High infra cost for scanning | 🟡 High | Lightweight Python binary, minimal resources |

---

## 3. CodeCTO Vision & Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Developer Layer"
        CLI["codecto CLI"]
        IDE["IDE Extensions"]
        HOOKS["Git Hooks"]
    end

    subgraph "Core Engine"
        ORCH["Orchestrator"]
        DISC["Discovery Engine"]
        PLUG["Plugin Manager"]
        CACHE["Cache Layer"]
        SCORE["Scoring Engine"]
    end

    subgraph "Scan Modules (Plugins)"
        SAST["SAST Engine"]
        SCA["Dependency Scanner"]
        SEC["Secrets Scanner"]
        QUAL["Quality Analyzer"]
        ARCH["Architecture Analyzer"]
        IAC["IaC Scanner"]
        DOCK["Docker Scanner"]
        K8S["K8s Scanner"]
        CLOUD["Cloud Scanner"]
        COMP["Compliance Mapper"]
        SUPPLY["Supply Chain Analyzer"]
        PERF["Performance Analyzer"]
    end

    subgraph "Output Layer"
        REPORT["Report Generator"]
        SARIF["SARIF Exporter"]
        FIX["Fix Engine"]
        PR["PR Generator"]
    end

    subgraph "AI Layer"
        AIREV["AI Security Reviewer"]
        AIFIX["AI Refactoring Advisor"]
        AICTO["AI CTO Advisor"]
        AICOMP["AI Compliance Advisor"]
    end

    subgraph "Enterprise Layer"
        DASH["Dashboard Server"]
        DB["Data Store"]
        AUTH["Auth / SSO / RBAC"]
        HIST["Historical Trends"]
        NOTIFY["Notifications"]
    end

    CLI --> ORCH
    IDE --> ORCH
    HOOKS --> ORCH

    ORCH --> DISC
    ORCH --> PLUG
    ORCH --> CACHE
    DISC --> PLUG

    PLUG --> SAST
    PLUG --> SCA
    PLUG --> SEC
    PLUG --> QUAL
    PLUG --> ARCH
    PLUG --> IAC
    PLUG --> DOCK
    PLUG --> K8S
    PLUG --> CLOUD
    PLUG --> COMP
    PLUG --> SUPPLY
    PLUG --> PERF

    SAST --> SCORE
    SCA --> SCORE
    SEC --> SCORE
    QUAL --> SCORE
    ARCH --> SCORE
    IAC --> SCORE

    SCORE --> REPORT
    REPORT --> SARIF
    REPORT --> FIX
    FIX --> PR

    SCORE --> AIREV
    SCORE --> AIFIX
    SCORE --> AICTO
    SCORE --> AICOMP

    ORCH --> DASH
    DASH --> DB
    DASH --> AUTH
    DASH --> HIST
    DASH --> NOTIFY
```

### Design Principles

1. **CLI-first, Dashboard-optional** — Works 100% offline with zero network dependency
2. **Scan only what matters** — Default quick scan (<10s), full scan opt-in
3. **Plugin everything** — Every scanner is a plugin, community can extend
4. **Profiles over flags** — Bundled presets for developer/devops/security/compliance workflows
5. **Incremental by default** — Git-aware, scan only changed files when possible
6. **Zero-config start** — Auto-detect language, framework, and package manager
7. **Low false positives** — Confidence scoring, reachability analysis, AI triage

---

## 4. Project Structure

```
codeCTO/
├── .gitignore
├── .env.example
├── LICENSE                          # Apache 2.0
├── README.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── pyproject.toml                   # Project configuration (uv/pip)
├── Makefile                         # Dev shortcuts
│
├── docs/                            # Documentation
│   ├── index.md
│   ├── architecture.md
│   ├── getting-started.md
│   ├── configuration.md
│   ├── plugins/
│   │   ├── writing-plugins.md
│   │   └── plugin-api.md
│   ├── cli-reference.md
│   ├── scoring.md
│   ├── ci-cd/
│   │   ├── github-actions.md
│   │   ├── gitlab-ci.md
│   │   └── jenkins.md
│   ├── enterprise/
│   │   ├── dashboard.md
│   │   └── deployment.md
│   └── api/
│       └── rest-api.md
│
├── src/
│   └── codecto/                     # Main package
│       ├── __init__.py
│       ├── __main__.py              # `python -m codecto`
│       │
│       ├── cli/                     # CLI Layer (Typer + Rich)
│       │   ├── __init__.py
│       │   ├── app.py               # Main CLI app
│       │   ├── commands/
│       │   │   ├── __init__.py
│       │   │   ├── scan.py           # `codecto scan`
│       │   │   ├── review.py         # `codecto review-pr`
│       │   │   ├── release.py        # `codecto release-check`
│       │   │   ├── watch.py          # `codecto watch`
│       │   │   ├── init.py           # `codecto init`
│       │   │   ├── report.py         # `codecto report`
│       │   │   ├── ask.py            # `codecto ask` (AI)
│       │   │   └── config.py         # `codecto config`
│       │   ├── output/
│       │   │   ├── __init__.py
│       │   │   ├── console.py        # Rich console output
│       │   │   ├── table.py          # Rich table formatters
│       │   │   └── progress.py       # Progress bars
│       │   └── themes.py             # Color themes
│       │
│       ├── core/                    # Core Engine
│       │   ├── __init__.py
│       │   ├── orchestrator.py       # Scan orchestration
│       │   ├── discovery.py          # Language/framework detection
│       │   ├── config.py             # Configuration management
│       │   ├── cache.py              # Scan result caching
│       │   ├── parallel.py           # Parallel scan execution
│       │   ├── git.py                # Git integration (diff, history)
│       │   ├── models.py             # Core data models
│       │   ├── severity.py           # Severity definitions
│       │   └── exceptions.py         # Custom exceptions
│       │
│       ├── plugins/                 # Plugin System
│       │   ├── __init__.py
│       │   ├── base.py               # BasePlugin protocol
│       │   ├── registry.py           # Plugin registry
│       │   ├── loader.py             # Dynamic plugin loading
│       │   └── manifest.py           # Plugin manifest schema
│       │
│       ├── scanners/                # Built-in Scan Modules
│       │   ├── __init__.py
│       │   │
│       │   ├── secrets/              # Secrets Scanner
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   ├── patterns.py       # Regex patterns
│       │   │   ├── entropy.py        # Entropy analysis
│       │   │   ├── verify.py         # Optional live verification
│       │   │   └── rules/
│       │   │       ├── aws.py
│       │   │       ├── gcp.py
│       │   │       ├── azure.py
│       │   │       ├── github.py
│       │   │       ├── generic.py
│       │   │       └── __init__.py
│       │   │
│       │   ├── sast/                 # Static Application Security Testing
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   ├── ast_analyzer.py   # AST-based analysis
│       │   │   ├── taint.py          # Taint tracking
│       │   │   ├── rules/
│       │   │   │   ├── __init__.py
│       │   │   │   ├── injection.py   # SQL, Cmd, Path injection
│       │   │   │   ├── crypto.py      # Weak crypto
│       │   │   │   ├── auth.py        # Auth flaws
│       │   │   │   ├── ssrf.py        # SSRF detection
│       │   │   │   └── owasp.py       # OWASP Top 10
│       │   │   └── languages/
│       │   │       ├── __init__.py
│       │   │       ├── python.py
│       │   │       ├── javascript.py
│       │   │       └── typescript.py
│       │   │
│       │   ├── quality/              # Code Quality Analyzer
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   ├── complexity.py     # Cyclomatic, cognitive complexity
│       │   │   ├── duplication.py    # Code duplication detection
│       │   │   ├── dead_code.py      # Dead code detection
│       │   │   ├── metrics.py        # LOC, maintainability index
│       │   │   └── naming.py         # Naming conventions
│       │   │
│       │   ├── dependencies/         # Dependency Scanner
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   ├── parsers/
│       │   │   │   ├── __init__.py
│       │   │   │   ├── pip.py         # requirements.txt, setup.py
│       │   │   │   ├── poetry.py      # pyproject.toml
│       │   │   │   ├── npm.py         # package.json, package-lock
│       │   │   │   └── go.py          # go.mod
│       │   │   ├── vulnerability.py  # CVE lookup
│       │   │   ├── license.py        # License analysis
│       │   │   └── sbom.py           # SBOM generation
│       │   │
│       │   ├── architecture/         # Architecture Analyzer
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   ├── coupling.py       # Coupling analysis
│       │   │   ├── cohesion.py       # Cohesion metrics
│       │   │   ├── dependencies.py   # Dependency graph
│       │   │   ├── patterns.py       # Anti-pattern detection
│       │   │   └── solid.py          # SOLID violations
│       │   │
│       │   ├── config_audit/         # Configuration Scanner
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   ├── env.py            # .env analysis
│       │   │   ├── yaml_scan.py      # YAML security
│       │   │   └── defaults.py       # Insecure defaults
│       │   │
│       │   ├── docker/               # Docker Scanner (v3)
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   ├── dockerfile.py     # Dockerfile analysis
│       │   │   └── best_practices.py
│       │   │
│       │   ├── kubernetes/           # Kubernetes Scanner (v3)
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   └── policies.py
│       │   │
│       │   ├── iac/                  # IaC Scanner (v3)
│       │   │   ├── __init__.py
│       │   │   ├── scanner.py
│       │   │   ├── terraform.py
│       │   │   └── cloudformation.py
│       │   │
│       │   └── performance/          # Performance Analyzer (v3)
│       │       ├── __init__.py
│       │       ├── scanner.py
│       │       └── patterns.py
│       │
│       ├── scoring/                 # Scoring Engine
│       │   ├── __init__.py
│       │   ├── engine.py             # Main scoring engine
│       │   ├── weights.py            # Score weights/formulas
│       │   ├── grades.py             # Letter grade mapping
│       │   └── profiles.py           # Scoring profiles
│       │
│       ├── fix/                     # Fix Engine
│       │   ├── __init__.py
│       │   ├── engine.py             # Fix generation engine
│       │   ├── patches.py            # Patch generation
│       │   ├── pr.py                 # PR generation
│       │   └── templates/            # Fix templates
│       │       └── __init__.py
│       │
│       ├── reports/                 # Report Generation
│       │   ├── __init__.py
│       │   ├── generator.py          # Report generator
│       │   ├── sarif.py              # SARIF format
│       │   ├── json_report.py        # JSON format
│       │   ├── html.py               # HTML report
│       │   ├── markdown.py           # Markdown report
│       │   └── templates/
│       │       └── report.html
│       │
│       ├── ai/                      # AI Layer (v2+)
│       │   ├── __init__.py
│       │   ├── reviewer.py           # AI Security Reviewer
│       │   ├── advisor.py            # AI CTO Advisor
│       │   ├── refactor.py           # AI Refactoring Advisor
│       │   ├── compliance.py         # AI Compliance Advisor
│       │   └── providers/
│       │       ├── __init__.py
│       │       ├── base.py
│       │       ├── openai.py
│       │       ├── anthropic.py
│       │       └── local.py          # Ollama/local LLM
│       │
│       ├── integrations/            # CI/CD Integrations
│       │   ├── __init__.py
│       │   ├── github.py             # GitHub Actions + API
│       │   ├── gitlab.py             # GitLab CI
│       │   ├── pre_commit.py         # Pre-commit hooks
│       │   └── notifications/
│       │       ├── __init__.py
│       │       ├── slack.py
│       │       ├── teams.py
│       │       └── email.py
│       │
│       ├── dashboard/               # Enterprise Dashboard (Enterprise)
│       │   ├── __init__.py
│       │   ├── server.py             # FastAPI server
│       │   ├── api/
│       │   │   ├── __init__.py
│       │   │   ├── routes.py
│       │   │   └── auth.py
│       │   ├── frontend/             # Static frontend assets
│       │   └── models/
│       │       ├── __init__.py
│       │       └── db.py
│       │
│       └── utils/                   # Shared Utilities
│           ├── __init__.py
│           ├── file_utils.py
│           ├── git_utils.py
│           ├── hash_utils.py
│           ├── logger.py
│           └── constants.py
│
├── tests/                           # Test Suite
│   ├── __init__.py
│   ├── conftest.py
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── test_discovery.py
│   │   ├── test_orchestrator.py
│   │   ├── scanners/
│   │   │   ├── __init__.py
│   │   │   ├── test_secrets.py
│   │   │   ├── test_sast.py
│   │   │   ├── test_quality.py
│   │   │   ├── test_dependencies.py
│   │   │   └── test_architecture.py
│   │   ├── test_scoring.py
│   │   └── test_reports.py
│   ├── integration/
│   │   ├── __init__.py
│   │   └── test_cli.py
│   └── fixtures/                    # Test fixtures
│       ├── python_project/
│       ├── js_project/
│       └── vulnerable_code/
│
├── examples/                        # Example configs & usage
│   ├── codecto.yml                  # Example config
│   ├── github-actions.yml
│   ├── gitlab-ci.yml
│   └── pre-commit-config.yml
│
├── plugins/                         # Community plugin examples
│   └── example-plugin/
│       ├── pyproject.toml
│       └── src/
│
└── scripts/                         # Dev scripts
    ├── setup-dev.sh
    └── run-benchmarks.sh
```

---

## 5. Development Phases & Roadmap

### Phase 1 — Foundation & Project Setup (Week 1)

> **Goal**: Establish project scaffolding, dev environment, core abstractions.

| Task | Priority | Effort |
|:---|:---|:---|
| Create project structure with all directories | 🔴 P0 | 2h |
| Setup `pyproject.toml` with dependencies | 🔴 P0 | 1h |
| Create Python venv `codeCTO-env` | 🔴 P0 | 30m |
| Setup `.gitignore`, `LICENSE`, `README.md` | 🔴 P0 | 1h |
| Implement core data models (`Finding`, `Severity`, `ScanResult`) | 🔴 P0 | 3h |
| Implement configuration system (YAML + defaults) | 🔴 P0 | 3h |
| Implement plugin base protocol (`BasePlugin`) | 🔴 P0 | 2h |
| Implement plugin registry & loader | 🔴 P0 | 3h |
| Implement discovery engine (language/framework detection) | 🟡 P1 | 3h |
| Setup logging with `structlog` | 🟡 P1 | 1h |
| Setup test framework with `pytest` | 🟡 P1 | 1h |
| Create `Makefile` with dev shortcuts | 🟡 P1 | 1h |

**Dependencies**: `typer`, `rich`, `pyyaml`, `pydantic`, `structlog`, `pytest`

---

### Phase 2 — CLI Shell & Orchestrator (Week 2)

> **Goal**: Working CLI with scan orchestration, profile system, output formatting.

| Task | Priority | Effort |
|:---|:---|:---|
| Implement CLI app with Typer | 🔴 P0 | 3h |
| Implement `codecto scan` command | 🔴 P0 | 4h |
| Implement `codecto init` command | 🟡 P1 | 2h |
| Implement `codecto config` command | 🟡 P1 | 2h |
| Implement scan orchestrator (module selection, parallel execution) | 🔴 P0 | 4h |
| Implement profile system (developer, security, devops, etc.) | 🔴 P0 | 3h |
| Implement Rich console output (tables, panels, progress bars) | 🔴 P0 | 3h |
| Implement `--changed` incremental scanning (git diff) | 🟡 P1 | 3h |
| Implement caching layer | 🟡 P1 | 2h |
| Write CLI integration tests | 🟡 P1 | 2h |

---

### Phase 3 — Core Scanners: Secrets + Quality (Week 3–4)

> **Goal**: First two scanners fully working — the ones developers will use daily.

#### Secrets Scanner

| Task | Priority | Effort |
|:---|:---|:---|
| Implement secrets scanner plugin interface | 🔴 P0 | 2h |
| Implement regex pattern matching engine | 🔴 P0 | 4h |
| Create 30+ secret patterns (AWS, GCP, Azure, GitHub, Stripe, etc.) | 🔴 P0 | 6h |
| Implement Shannon entropy analysis | 🔴 P0 | 3h |
| Implement git history scanning | 🟡 P1 | 4h |
| Implement allowlist/ignore system | 🟡 P1 | 2h |
| Implement optional live credential verification | 🟢 P2 | 4h |
| Write comprehensive unit tests (200+ test cases) | 🔴 P0 | 4h |

#### Quality Analyzer

| Task | Priority | Effort |
|:---|:---|:---|
| Implement quality scanner plugin interface | 🔴 P0 | 2h |
| Implement cyclomatic complexity calculator | 🔴 P0 | 4h |
| Implement cognitive complexity calculator | 🔴 P0 | 3h |
| Implement dead code detection (unused imports, variables, functions) | 🔴 P0 | 6h |
| Implement code duplication detection (Rabin-Karp fingerprinting) | 🟡 P1 | 6h |
| Implement file/function/class length checks | 🔴 P0 | 2h |
| Implement maintainability index calculation | 🟡 P1 | 3h |
| Write unit tests | 🔴 P0 | 4h |

---

### Phase 4 — Core Scanners: SAST + Dependencies (Week 5–6)

> **Goal**: Security vulnerability detection and dependency analysis.

#### SAST Engine

| Task | Priority | Effort |
|:---|:---|:---|
| Implement SAST scanner plugin interface | 🔴 P0 | 2h |
| Implement Python AST analyzer | 🔴 P0 | 6h |
| Implement taint tracking (source → sink analysis) | 🔴 P0 | 8h |
| Implement SQL injection detection | 🔴 P0 | 4h |
| Implement command injection detection | 🔴 P0 | 3h |
| Implement path traversal detection | 🔴 P0 | 3h |
| Implement SSRF detection | 🟡 P1 | 3h |
| Implement weak crypto detection | 🟡 P1 | 3h |
| Implement hardcoded credential detection (cross-validates with secrets) | 🟡 P1 | 2h |
| Implement insecure deserialization detection | 🟡 P1 | 3h |
| Create OWASP Top 10 rule set | 🔴 P0 | 6h |
| Implement JavaScript/TypeScript AST analysis (tree-sitter) | 🟡 P1 | 8h |
| Write unit tests with vulnerable code fixtures | 🔴 P0 | 6h |

#### Dependency Scanner

| Task | Priority | Effort |
|:---|:---|:---|
| Implement dependency scanner plugin interface | 🔴 P0 | 2h |
| Implement `requirements.txt` parser | 🔴 P0 | 2h |
| Implement `pyproject.toml` (Poetry/PDM) parser | 🔴 P0 | 2h |
| Implement `package.json` / `package-lock.json` parser | 🟡 P1 | 3h |
| Implement OSV API integration for CVE lookup | 🔴 P0 | 4h |
| Implement version pinning checks | 🔴 P0 | 2h |
| Implement abandoned/unmaintained package detection | 🟡 P1 | 3h |
| Implement license analysis (SPDX identifiers) | 🟡 P1 | 4h |
| Implement SBOM generation (CycloneDX) | 🟡 P1 | 4h |
| Write unit tests | 🔴 P0 | 4h |

---

### Phase 5 — Scoring, Reports & Architecture Scanner (Week 7–8)

> **Goal**: Unified scoring, report generation, and architecture analysis.

#### Scoring Engine

| Task | Priority | Effort |
|:---|:---|:---|
| Implement weighted scoring formulas | 🔴 P0 | 4h |
| Implement Security Score (0–100) | 🔴 P0 | 2h |
| Implement Quality Score (0–100) | 🔴 P0 | 2h |
| Implement Maintainability Score (0–100) | 🔴 P0 | 2h |
| Implement Architecture Score (0–100) | 🟡 P1 | 2h |
| Implement Compliance Score (0–100) | 🟡 P1 | 2h |
| Implement Overall CTO Score (0–100) | 🔴 P0 | 2h |
| Implement letter grade mapping (A+ to F) | 🔴 P0 | 1h |
| Write tests for scoring edge cases | 🔴 P0 | 3h |

#### Report Generator

| Task | Priority | Effort |
|:---|:---|:---|
| Implement JSON report format | 🔴 P0 | 2h |
| Implement SARIF output | 🔴 P0 | 4h |
| Implement Markdown report | 🟡 P1 | 3h |
| Implement HTML report with embedded charts | 🟡 P1 | 6h |
| Implement `codecto report` command | 🔴 P0 | 2h |

#### Architecture Analyzer

| Task | Priority | Effort |
|:---|:---|:---|
| Implement import/dependency graph builder | 🔴 P0 | 4h |
| Implement circular dependency detection | 🔴 P0 | 3h |
| Implement coupling metrics (afferent/efferent) | 🟡 P1 | 4h |
| Implement god object detection | 🟡 P1 | 3h |
| Implement SOLID violation detection (SRP focus) | 🟡 P1 | 4h |
| Write unit tests | 🔴 P0 | 3h |

---

### Phase 6 — Configuration Scanner & CI/CD Integration (Week 9–10)

> **Goal**: Config auditing, CI/CD gates, pre-commit hooks, notifications.

| Task | Priority | Effort |
|:---|:---|:---|
| Implement `.env` file scanner | 🔴 P0 | 3h |
| Implement YAML/JSON/TOML config scanner | 🟡 P1 | 4h |
| Implement insecure defaults detection | 🟡 P1 | 3h |
| Implement `codecto review-pr` command | 🔴 P0 | 6h |
| Implement `codecto release-check` command | 🟡 P1 | 4h |
| Create GitHub Actions workflow template | 🔴 P0 | 3h |
| Create GitLab CI template | 🟡 P1 | 2h |
| Implement pre-commit hook integration | 🔴 P0 | 3h |
| Implement CI gate logic (block on critical findings) | 🔴 P0 | 3h |
| Implement Slack notification integration | 🟡 P1 | 3h |

---

### Phase 7 — Fix Engine & AI Layer (Week 11–14)

> **Goal**: AI-powered remediation, fix suggestions, and PR generation.

| Task | Priority | Effort |
|:---|:---|:---|
| Implement fix engine core (finding → fix mapping) | 🔴 P0 | 6h |
| Implement diff patch generation | 🔴 P0 | 4h |
| Implement fix templates for common vulnerabilities | 🔴 P0 | 8h |
| Implement `--auto-fix` mode (safe fixes only) | 🟡 P1 | 6h |
| Implement PR generation (GitHub API) | 🟡 P1 | 6h |
| Implement AI Security Reviewer (LLM integration) | 🟡 P1 | 8h |
| Implement AI Refactoring Advisor | 🟢 P2 | 6h |
| Implement AI Compliance Advisor | 🟢 P2 | 6h |
| Implement `codecto ask` interactive AI assistant | 🟢 P2 | 4h |
| Implement multi-LLM provider support (OpenAI, Anthropic, Ollama) | 🟡 P1 | 4h |

---

### Phase 8 — Docker, K8s, IaC, Watch Mode (Week 15–20)

> **Goal**: Extended scanning capabilities and developer experience features.

| Task | Priority | Effort |
|:---|:---|:---|
| Implement Dockerfile scanner | 🟡 P1 | 6h |
| Implement Kubernetes manifest scanner | 🟡 P1 | 6h |
| Implement Terraform scanner | 🟡 P1 | 8h |
| Implement `codecto watch` mode | 🟡 P1 | 8h |
| Implement compliance mapping (GDPR, SOC2, CIS, NIST) | 🟡 P1 | 6h |
| Implement performance pattern detection | 🟢 P2 | 6h |
| Implement supply chain analysis | 🟢 P2 | 6h |
| Implement cloud posture scanning | 🟢 P2 | 8h |

---

## 6. Module Breakdown

### Core Modules (MVP)

| Module | Description | Input | Output |
|:---|:---|:---|:---|
| **Discovery** | Auto-detect language, framework, package manager | Directory path | `ProjectManifest` |
| **Orchestrator** | Coordinate scan execution, parallel dispatch | Config + Manifest | `ScanResult[]` |
| **Secrets** | Detect leaked credentials, API keys, tokens | File contents | `Finding[]` |
| **Quality** | Measure complexity, dead code, duplication | AST | `Finding[]` + `Metrics` |
| **SAST** | Find security vulnerabilities (OWASP Top 10) | AST + taint graph | `Finding[]` |
| **Dependencies** | Scan packages for CVEs, license issues | Lock files | `Finding[]` + `SBOM` |
| **Architecture** | Detect coupling, circular deps, god objects | Import graph | `Finding[]` + `Metrics` |
| **Scoring** | Calculate weighted scores (0–100) | `Finding[]` | `ScoreCard` |
| **Reports** | Generate SARIF, JSON, HTML, Markdown | `ScanResult` | Report files |

### Extended Modules (v2–v3)

| Module | Description | Phase |
|:---|:---|:---|
| **Config Audit** | Scan .env, YAML, TOML for insecure settings | v2 |
| **Fix Engine** | Generate patches, diff suggestions | v2 |
| **AI Layer** | LLM-powered explanations and suggestions | v2 |
| **Docker** | Dockerfile and image analysis | v3 |
| **Kubernetes** | K8s manifest security | v3 |
| **IaC** | Terraform, CloudFormation analysis | v3 |
| **Cloud** | AWS/GCP/Azure posture checks | v3 |
| **Performance** | N+1 queries, blocking I/O, resource leaks | v3 |
| **Supply Chain** | SBOM, dependency confusion, typosquatting | v3 |
| **Dashboard** | Web UI, historical trends, team metrics | Enterprise |

---

## 7. Data Model & Database Schema

### Core Models

```python
# src/codecto/core/models.py

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

class Severity(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

class FindingCategory(Enum):
    SECURITY = "security"
    QUALITY = "quality"
    SECRET = "secret"
    DEPENDENCY = "dependency"
    ARCHITECTURE = "architecture"
    CONFIGURATION = "configuration"
    PERFORMANCE = "performance"
    COMPLIANCE = "compliance"

class ConfidenceLevel(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

@dataclass
class Location:
    file_path: str
    start_line: int
    end_line: int
    start_col: Optional[int] = None
    end_col: Optional[int] = None
    snippet: Optional[str] = None

@dataclass
class Finding:
    id: str                              # Unique finding ID (e.g., "SEC-001")
    title: str                           # Human-readable title
    description: str                     # Detailed description
    severity: Severity
    category: FindingCategory
    confidence: ConfidenceLevel
    location: Location
    rule_id: str                         # Rule that triggered this
    scanner: str                         # Scanner that found it
    cwe_id: Optional[str] = None         # CWE reference
    owasp_id: Optional[str] = None       # OWASP reference
    cvss_score: Optional[float] = None   # CVSS score
    fix_suggestion: Optional[str] = None # Suggested fix
    references: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    fingerprint: Optional[str] = None    # For deduplication
    timestamp: datetime = field(default_factory=datetime.utcnow)

@dataclass
class ScoreCard:
    security_score: float        # 0–100
    quality_score: float         # 0–100
    maintainability_score: float # 0–100
    architecture_score: float    # 0–100
    compliance_score: float      # 0–100
    overall_score: float         # 0–100 (CTO Score)
    grade: str                   # A+, A, B, C, D, F

@dataclass
class ScanResult:
    project_name: str
    scan_id: str
    timestamp: datetime
    duration_seconds: float
    findings: list[Finding]
    scores: ScoreCard
    scanners_run: list[str]
    files_scanned: int
    lines_scanned: int
    languages_detected: list[str]
    frameworks_detected: list[str]
    metadata: dict = field(default_factory=dict)
```

### Enterprise Database Schema (PostgreSQL)

```sql
-- Scan history
CREATE TABLE scans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id),
    scan_type VARCHAR(50),          -- 'full', 'incremental', 'pr'
    profile VARCHAR(50),            -- 'developer', 'security', etc.
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    duration_ms INTEGER,
    files_scanned INTEGER,
    lines_scanned INTEGER,
    commit_sha VARCHAR(40),
    branch VARCHAR(255),
    triggered_by VARCHAR(100),      -- 'cli', 'ci', 'hook', 'schedule'
    metadata JSONB
);

-- Findings
CREATE TABLE findings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scan_id UUID REFERENCES scans(id),
    finding_id VARCHAR(50),
    title TEXT,
    description TEXT,
    severity VARCHAR(20),
    category VARCHAR(50),
    confidence VARCHAR(20),
    file_path TEXT,
    start_line INTEGER,
    end_line INTEGER,
    snippet TEXT,
    rule_id VARCHAR(100),
    scanner VARCHAR(50),
    cwe_id VARCHAR(20),
    owasp_id VARCHAR(20),
    cvss_score DECIMAL(3,1),
    fix_suggestion TEXT,
    fingerprint VARCHAR(64),
    status VARCHAR(20) DEFAULT 'open', -- 'open', 'fixed', 'suppressed', 'false_positive'
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Scores
CREATE TABLE scores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scan_id UUID REFERENCES scans(id),
    security_score DECIMAL(5,2),
    quality_score DECIMAL(5,2),
    maintainability_score DECIMAL(5,2),
    architecture_score DECIMAL(5,2),
    compliance_score DECIMAL(5,2),
    overall_score DECIMAL(5,2),
    grade VARCHAR(2),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Projects
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255),
    repo_url TEXT,
    default_branch VARCHAR(255) DEFAULT 'main',
    languages JSONB,
    frameworks JSONB,
    team_id UUID REFERENCES teams(id),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Teams
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255),
    org_id UUID REFERENCES organizations(id),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 8. CLI Design

### Command Structure

```bash
codecto                              # Show help
codecto scan                         # Quick scan (secrets + quality + basic SAST + deps)
codecto scan --secrets               # Only secrets
codecto scan --sast                  # Only SAST
codecto scan --quality               # Only quality
codecto scan --dependencies          # Only dependencies
codecto scan --architecture          # Only architecture
codecto scan --config                # Only configuration audit
codecto scan --docker                # Only Docker
codecto scan --k8s                   # Only Kubernetes
codecto scan --terraform             # Only Terraform/IaC
codecto scan --cloud                 # Only cloud posture
codecto scan --all                   # Everything

# Profiles
codecto scan --profile developer     # secrets + sast + quality + deps
codecto scan --profile security      # secrets + sast + deps + supply-chain
codecto scan --profile devops        # docker + k8s + terraform + ci/cd
codecto scan --profile compliance    # gdpr + soc2 + iso27001 + cis
codecto scan --profile enterprise    # everything

# Modes
codecto scan --changed               # Only scan changed files (git diff)
codecto scan --auto-fix              # Apply safe fixes automatically
codecto scan --block-critical        # Exit non-zero if critical findings
codecto review-pr                    # Scan PR changes
codecto release-check                # Pre-release validation
codecto watch                        # Continuous watch mode

# Reporting
codecto report                       # Generate reports
codecto report --format sarif        # SARIF output
codecto report --format html         # HTML report
codecto report --format json         # JSON output

# AI
codecto ask "Why is this dangerous?" # AI knowledge assistant
codecto review-pr --ai               # AI-powered PR review

# Setup
codecto init                         # Create .codecto.yml config
codecto config set key value         # Modify config
```

### Output Example

```
╭─────────────────────────────────────────────────────────╮
│                   🛡️  CodeCTO v0.1.0                    │
│               CTO-in-a-Box · Code Auditor               │
╰─────────────────────────────────────────────────────────╯

Scanning: /home/user/my-project
Languages: Python (87%), JavaScript (13%)
Frameworks: FastAPI, React
Files: 142 · Lines: 18,420

▸ Secrets Scanner    ████████████████████████ 100% (2.1s)
▸ Quality Analyzer   ████████████████████████ 100% (1.8s)
▸ SAST Engine        ████████████████████████ 100% (3.2s)
▸ Dependency Scanner ████████████████████████ 100% (1.5s)

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                    📊 CTO Score: 72/100 (B)             ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

┌─────────────┬───────┬───────┐
│ Category    │ Score │ Grade │
├─────────────┼───────┼───────┤
│ Security    │ 65    │ C     │
│ Quality     │ 78    │ B     │
│ Maintain.   │ 80    │ A     │
│ Architecture│ 70    │ B     │
│ Compliance  │ 68    │ C     │
└─────────────┴───────┴───────┘

🔴 CRITICAL (2)
  SEC-001  Hardcoded AWS Access Key    src/config.py:42
  SEC-002  SQL Injection               src/api/users.py:88

🟡 HIGH (5)
  DEP-001  CVE-2024-1234 in requests   requirements.txt:8
  QUA-001  Function too complex (CC=28) src/handlers.py:120
  ...

🟢 MEDIUM (12) · 🔵 LOW (8) · ℹ INFO (15)

Total: 42 findings · Scan time: 8.6s
```

---

## 9. Plugin Architecture

### Plugin Protocol

```python
# src/codecto/plugins/base.py

from typing import Protocol, runtime_checkable
from codecto.core.models import Finding, ScanResult

@runtime_checkable
class ScannerPlugin(Protocol):
    """Base protocol for all scanner plugins."""

    @property
    def name(self) -> str:
        """Unique plugin name."""
        ...

    @property
    def version(self) -> str:
        """Plugin version."""
        ...

    @property
    def description(self) -> str:
        """Human-readable description."""
        ...

    @property
    def categories(self) -> list[str]:
        """Finding categories this plugin produces."""
        ...

    def configure(self, config: dict) -> None:
        """Configure the plugin with project-specific settings."""
        ...

    def scan(self, context: "ScanContext") -> list[Finding]:
        """Execute the scan and return findings."""
        ...

    def supports_language(self, language: str) -> bool:
        """Check if this plugin supports the given language."""
        ...
```

### Plugin Discovery

Plugins are discovered via Python entry points:

```toml
# In a community plugin's pyproject.toml
[project.entry-points."codecto.plugins"]
my_custom_scanner = "my_plugin:MyScanner"
```

### Plugin Manifest

```yaml
# plugin.yml
name: "codecto-terraform-advanced"
version: "1.0.0"
description: "Advanced Terraform security rules"
author: "community"
categories: ["iac", "security", "compliance"]
languages: ["hcl"]
min_codecto_version: "0.2.0"
dependencies:
  - python-hcl2>=4.0
```

---

## 10. Scoring Engine

### Formula Design

```
Security Score = 100 - Σ(severity_weight × finding_count × confidence_factor)

Where:
  CRITICAL = 15 points per finding
  HIGH     = 8 points per finding
  MEDIUM   = 3 points per finding
  LOW      = 1 point per finding
  INFO     = 0 points

  Confidence factor:
    HIGH   = 1.0
    MEDIUM = 0.7
    LOW    = 0.4

  Floor: 0 (cannot go negative)
```

```
Quality Score = weighted_average(
    complexity_score × 0.30,
    duplication_score × 0.20,
    dead_code_score × 0.15,
    maintainability_index × 0.20,
    documentation_score × 0.15
)
```

```
Overall CTO Score = weighted_average(
    security_score × 0.30,
    quality_score × 0.25,
    maintainability_score × 0.20,
    architecture_score × 0.15,
    compliance_score × 0.10
)
```

### Grade Mapping

| Score Range | Grade |
|:---|:---|
| 95–100 | A+ |
| 85–94 | A |
| 75–84 | B |
| 65–74 | C |
| 50–64 | D |
| 0–49 | F |

---

## 11. AI Feature Roadmap

### v2 — AI Security Reviewer

- Explain vulnerabilities in plain English
- Provide attack scenarios
- Map to CWE/OWASP references
- Suggest remediation steps

### v2 — AI Refactoring Advisor

- Suggest cleaner code patterns
- Recommend SOLID improvements
- Generate before/after examples

### v3 — AI CTO Advisor

- Architecture recommendations
- Technical debt predictions
- Risk forecasting from historical data

### v3 — AI Compliance Advisor

- Auto-map findings to GDPR/SOC2/ISO27001
- Generate compliance reports
- Suggest control implementations

### Enterprise — AI PR Reviewer

- Review pull requests like a senior security engineer
- Comment directly on PRs with findings and suggestions

### LLM Provider Support

| Provider | Model | Use Case |
|:---|:---|:---|
| OpenAI | GPT-4 | General explanations, code review |
| Anthropic | Claude | Detailed analysis, long context |
| Ollama | Llama/Mistral | Offline mode, privacy-sensitive |
| Google | Gemini | Alternative provider |

---

## 12. Enterprise Roadmap

### Enterprise v1 (Month 6+)

- FastAPI dashboard server
- PostgreSQL data store
- Historical trend tracking
- Team/project management
- Basic SSO (OAuth2)

### Enterprise v2 (Month 9+)

- RBAC with fine-grained permissions
- Executive dashboards
- Risk heatmaps
- Automated reporting (weekly/monthly)
- Slack/Teams/Jira integration

### Enterprise v3 (Month 12+)

- LDAP/SAML SSO
- Audit logging
- Multi-tenant architecture
- ClickHouse for analytics
- Benchmarking (team vs team)

---

## 13. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|:---|:---|:---|:---|
| Scope creep — too many scanners too early | 🔴 High | 🔴 High | Strict phase gates, MVP-first approach |
| High false positive rates erode trust | 🟡 Medium | 🔴 High | Confidence scoring, allowlists, AI triage |
| Performance degrades with large codebases | 🟡 Medium | 🟡 Medium | Incremental scanning, parallel execution, caching |
| Plugin API instability breaks community plugins | 🟡 Medium | 🟡 Medium | Semantic versioning, deprecation warnings |
| CVE database API rate limits | 🟡 Medium | 🟢 Low | Local caching, OSV (free, no limits) |
| AI features depend on external APIs | 🟡 Medium | 🟡 Medium | Support Ollama for fully offline operation |
| Competing with well-funded tools (Snyk, SonarQube) | 🔴 High | 🟡 Medium | Focus on unified experience, open-source moat |

---

## 14. Monetization & Open-Source Strategy

### Open-Source Core (Apache 2.0)

**Free forever:**
- CLI tool
- All built-in scanners (secrets, SAST, quality, deps, architecture)
- Scoring engine
- SARIF/JSON/Markdown reports
- Pre-commit hooks
- GitHub Actions / GitLab CI templates
- Plugin SDK
- Community plugins

### Enterprise (Paid License)

**Monetizable features:**
- Dashboard server (self-hosted)
- Historical trend tracking
- Team management & RBAC
- SSO (SAML/LDAP)
- Executive reporting
- Risk heatmaps & benchmarking
- Priority support
- Custom rule development
- AI-powered PR reviewer (hosted)

### Pricing Model

| Tier | Price | Target |
|:---|:---|:---|
| **Community** | Free | Individual developers, open-source projects |
| **Team** | $15/dev/mo | Small teams (≤25 devs) |
| **Enterprise** | $40/dev/mo | Large orgs with compliance needs |
| **On-Premises** | Custom | Regulated industries (finance, healthcare) |

### Key Differentiator vs Competitors

| vs SonarQube | 10x lighter, faster, better CLI, unified scanning |
|:---|:---|
| vs Snyk | Free core, no vendor lock-in, broader scanning |
| vs Semgrep | Adds code quality, architecture, scoring |
| vs Trivy | Adds SAST, quality, scoring, AI remediation |

---

## 15. Verification Plan

### Automated Tests

```bash
# Unit tests
pytest tests/unit/ -v --cov=src/codecto --cov-report=html

# Integration tests
pytest tests/integration/ -v

# Benchmark tests
python scripts/run-benchmarks.sh
```

### Manual Verification

1. **Scan a real Python project** (e.g., FastAPI, Flask) — verify findings are accurate
2. **Scan vulnerable test fixtures** — verify known vulnerabilities are detected
3. **False positive testing** — scan clean code, expect zero false positives
4. **Performance testing** — scan 10K+ file project in <30 seconds
5. **CLI UX testing** — verify Rich output renders correctly in multiple terminals
6. **CI/CD testing** — run in GitHub Actions, verify exit codes and SARIF upload

### Quality Gates for Each Phase

| Phase | Gate Criteria |
|:---|:---|
| Phase 1 | All models validate, plugin system loads |
| Phase 2 | CLI renders correctly, `codecto scan` runs without error |
| Phase 3 | Secrets: >95% recall on test fixtures. Quality: complexity matches hand-calculated values |
| Phase 4 | SAST: Detects all OWASP Top 10 in fixtures. Deps: CVE lookup returns correct results |
| Phase 5 | Scores match expected values for known projects. Reports render correctly |
| Phase 6 | CI gate blocks on critical findings. Pre-commit hook works |
| Phase 7 | AI explanations are coherent. Auto-fix doesn't break code |
| Phase 8 | Docker/K8s/Terraform scanners detect known misconfigurations |

---

## Open Questions

> [!IMPORTANT]
> ### Questions That Need Your Input

1. **Phase 1 Priority**: Should we start Phase 1 (project scaffolding + core models + plugin system) immediately after approval? I recommend this as it's purely foundational.

2. **Python Version**: Should we target Python 3.11+ or 3.12+ minimum? (3.12+ gives us better performance and `type` statement support)

3. **Package Manager**: Should we use `uv` (extremely fast, modern) or `pip` (universal compatibility) for dependency management? I recommend `uv` with a `pip`-compatible fallback.

4. **Tree-sitter for Multi-Language**: For JavaScript/TypeScript analysis, should we use `tree-sitter` (fast, multi-language) from the start, or begin with Python's `ast` module only and add tree-sitter later?

5. **AI Provider Priority**: Which LLM provider should we prioritize first? OpenAI (most popular), Anthropic (best for code), or Ollama (fully offline)?

6. **License**: Apache 2.0 (permissive, enterprise-friendly) or AGPL (forces contributions back)? I recommend Apache 2.0 for adoption.

7. **CLI Name**: Should the command be `codecto` (from CodeCTO) or `cto` (shorter)? The examples use `codecto`.

> [!NOTE]
> ### Design Decisions Made
>
> - **Framework**: Typer + Rich for CLI (modern, type-safe, beautiful output)
> - **Config**: YAML-based (`.codecto.yml`) with sensible defaults
> - **Data Models**: Pydantic v2 for validation, dataclasses for internal models
> - **Testing**: pytest with fixtures of known-vulnerable code
> - **Reports**: SARIF as primary machine-readable format (GitHub/GitLab native support)
> - **Plugin System**: Python entry points + Protocol-based interface
> - **Scanning Default**: Quick scan (secrets + quality + basic SAST + deps) — NOT full scan
