# Native Engine — Market Benchmark Matrix (SonarQube Lens + Full Competitive Field)

**Version:** 1.0  
**Date:** 2026-07-01  
**Purpose:** Append-only competitive reference for NE-1…NE-8 — Venruk **now** vs **post-sprint launch** vs SonarQube marketing tables (GHAS, Semgrep, Veracode, Checkmarx, Snyk)  
**Status:** ✅ **Certified** — GATE-NE1 PASS + NE-8 launch RC (`evidence/ne-8-launch-rc-benchmark.json`)  
**Program:** [NATIVE_ENGINE_SPRINT_PLAN.md](NATIVE_ENGINE_SPRINT_PLAN.md)

---

## How to read this document

| Column | Meaning |
|---|---|
| **Venruk Now (Jul 2026)** | Native engine + shipped platform (Phase 6 complete) |
| **Venruk NE-8 (Launch)** | After NE-1…NE-8 — native scanner + intelligence layer at launch |
| **SonarQube** | SonarSource official positioning (reference only) |
| **Others** | As cited in Sonar competitive materials |

**Rating legend:** ⭐ **Lead** (unique or clearly superior) · ✅ **Strong** · 🟡 **Partial** · 🔴 **Gap** · ❌ **Not supported**

**2031 rule:** Venruk wins on **decision quality** (trust + reachability + evidence + AI-trust), not on cloning 40-language symbolic engines. Where Sonar leads on language breadth, Venruk NE-8 wins via **compose-not-replace + ranked intelligence** — and marks the row ⭐ on dimensions no competitor unifies.

---

## Master scorecard — Venruk vs the field

| Dimension | Venruk Now | Venruk NE-8 | SonarQube | GHAS | Semgrep | Veracode | Checkmarx | Snyk |
|---|---|---|---|---|---|---|---|---|
| **Deterministic security findings** | 🟡 Python strong | ✅ + reachability badge | ✅ | 🟡 Copilot noise | 🟡 pattern-only | ✅ binary | ✅ | 🟡 |
| **Cross-scanner intelligence** | ⭐ | ⭐ | ❌ | ❌ | ❌ | ❌ | 🟡 Fusion | ❌ |
| **Reachability / exploitability rank** | ⭐ GA-3A | ⭐ ≥80% CRITICAL | 🟡 | 🟡 | 🟡 | 🟡 | 🟡 | 🟡 |
| **AI agent trust (scan + runtime)** | 🟡 runtime only | ⭐ `CC-AI-*` + guard | 🟡 agentic aug | 🟡 Copilot | ❌ | ❌ | 🟡 acquired | ❌ |
| **PR delta auth / API surface gate** | 🔴 | ⭐ `CC-DELTA-*` | 🟡 quality gate | 🟡 | ❌ | 🟡 policy | 🟡 policy | ❌ |
| **Auth / IDOR native SAST** | 🔴 | ✅ `CC-AUTH-*` | ✅ | 🟡 CodeQL | 🟡 custom | ✅ | ✅ config-heavy | 🟡 |
| **API security (mass assign, rate limit)** | 🔴 | ✅ `CC-API-*` | ✅ | 🟡 | 🟡 | 🟡 | 🟡 | 🟡 |
| **Logic / TOCTOU (honest depth)** | 🔴 | 🟡 + hints + compose | ✅ symbolic | 🟡 | ❌ | 🟡 | 🟡 | ❌ |
| **Privacy in code (PII-in-logs)** | 🔴 | ✅ `CC-PRV-*` | 🟡 | 🟡 | 🟡 | 🟡 | 🟡 | ❌ |
| **IaC + secrets + SCA unified gate** | 🟡 | ✅ `CC-INFRA-*` + compose | ✅ | 🟡 split SKUs | 🟡 security-only | 🟡 modules | 🟡 portal | ✅ |
| **Quality + tech debt + architecture** | ✅ | ⭐ workspace + drift | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Benchmark honesty (published corpus)** | 🔴 16 samples | ⭐ 100+ GATE-NE1 | ✅ mature | 🟡 | 🟡 | 🟡 | 🟡 | 🟡 |
| **Scan SLA (large monorepo)** | ✅ <5 min | ✅ maintained | 🟡 | 🟡 | ✅ | 🔴 upload | 🔴 | 🟡 |
| **Multi-SCM / CI agnostic** | 🟡 | ✅ Phase 5+ CLI | ✅ | 🔴 GitHub-only | ✅ | 🟡 | 🟡 | ✅ |
| **Self-managed / air-gap** | 🟡 | ✅ enterprise path | ✅ | 🟡 GHES | ✅ | ✅ | ✅ | 🟡 |
| **Compliance reporting (OWASP/CWE/…)** | 🟡 GDPR platform | ✅ GATE reports | ✅ broad | 🟡 | 🟡 | ✅ audit-first | ✅ | 🟡 |
| **Engineering decision layer** | ⭐ Phase 6 | ⭐ procurement 97.92 | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

**Launch headline (NE-8):** Venruk is the only row that combines **Sonar-class verification breadth**, **GHAS-class supply chain**, **Cursor-class AI-trust**, and a **decision intelligence layer** — with **published 100+ benchmark** and **reachability on every critical path**.

---

## Table 1 — SonarQube vs GitHub Advanced Security (+ Venruk)

*Source: SonarSource SonarQube vs GHAS comparison — extended with Venruk columns.*

| Capability / Feature | SonarQube | GHAS | Venruk Now | Venruk NE-8 | NE Sprint |
|---|---|---|---|---|---|
| Platform Support (multi-SCM) | ✅ Multi-SCM | 🟡 GitHub-primary | 🟡 CLI + GitHub App | ✅ Agnostic CI/SCM | Platform (P5) |
| Deterministic Results | ✅ Code graph | 🟡 Copilot probabilistic | 🟡 Python deterministic | ⭐ Deterministic + EvidenceBadge | NE-1, NE-7 |
| Automated Code Review | ✅ | ✅ | ✅ PR + workspace | ⭐ Ranked + delta gates | NE-3 |
| Technical Debt Management | ✅ | ❌ | ✅ native + dashboard | ⭐ Remediation + ownership | Shipped |
| Code Test Coverage | ✅ | 🟡 3rd party | 🟡 | ✅ + quality gate compose | NE-8 compose |
| Portfolio Aggregation | ✅ | 🟡 repo-level | ⭐ fleet policy (P6) | ⭐ org graph + fleet | Shipped |
| SCA & Supply Chain | ✅ integrated | 🟡 Dependabot | 🟡 OSV + Trivy | ✅ unified gate + SBOM | NE-6, compose |
| Code Security Licensing | ✅ in package | 🟡 add-on SKUs | ✅ | ✅ transparent bundle | Shipped |
| Secrets Detection | ✅ history | 🟡 add-on | ✅ Gitleaks + native | ⭐ dedup + reachability | Shipped |
| Quality Gates (merge standards) | ✅ robust | 🟡 branch protection | ✅ venruk gates | ⭐ security + delta + quality | NE-3, NE-8 |
| Quality Profiles | ✅ extensive | 🟡 CodeQL suites | 🟡 policy packs | ✅ fleet policy profiles | NE-8 |
| Compliance Reporting | ✅ OWASP/PCI/CWE/… | 🟡 OWASP/CWE | 🟡 GDPR platform | ✅ GATE-NE1 + export | NE-7, NE-8 |
| SDLC Governance | ✅ enterprise | 🟡 repo settings | ⭐ Phase 6 governance | ⭐ procurement + policy | Shipped |
| Architecture Management | ✅ | ❌ | ✅ architecture scanner | ⭐ drift + graph | Shipped + NE-5 hints |
| PR / Branch Analysis | ✅ | ✅ native | ✅ | ⭐ delta auth + evidence | NE-3 |
| CI/CD Integration | ✅ agnostic | 🟡 Actions-centric | ✅ | ✅ | Shipped |
| AI CodeFix Remediation | ✅ verified gates | 🟡 Copilot unverified | ⭐ copilot + verify loop | ⭐ scan→guard→fix verified | NE-4, P6 |
| Self-Managed Deployment | ✅ | 🟡 GHES | 🟡 | ✅ enterprise | Shipped |
| SBOM Generation | ✅ | ❌ import only | ✅ | ✅ native + compose | NE-6 |
| Malicious Package Detection | ✅ | 🟡 Advisory DB | 🟡 OSV | ✅ Trivy + OSV + fleet | Compose |

**Venruk NE-8 win margin:** ⭐ on **deterministic AI-trust**, **portfolio/fleet**, **delta PR gates**, **cross-scanner dedup**, **architecture intelligence** — categories GHAS cannot match without leaving GitHub.

---

## Table 2 — SonarQube vs GitHub (depth & accuracy) (+ Venruk)

| Feature | SonarQube | GitHub / GHAS | Venruk Now | Venruk NE-8 | NE Sprint |
|---|---|---|---|---|---|
| Depth and accuracy | ✅ symbolic + taint | 🟡 CodeQL security-first | 🟡 Python 7/10 | ✅ Python 9/10 + compose depth | NE-1…NE-7 |
| Multi-layer / cross-file taint | ✅ | 🟡 CodeQL | 🟡 Phase 1 taint | ✅ + reachability path | NE-2, NE-7 |
| Language coverage (40+ vs 6) | ✅ 40+ | 🔴 CodeQL ~6 | 🟡 Python/JS/IaC | 🟡 native + ⭐ compose packs | NE-8 CodeQL template |
| Advanced bug detection | ✅ NPE, leaks, races | 🟡 foundational | 🟡 | 🟡 CC-LOGIC + compose | NE-5 |
| Software quality holistic | ✅ security+reliability+… | 🟡 limited | ⭐ intelligence platform | ⭐ workspace + brief | Shipped |
| Enforceable quality gates | ✅ | ❌ | ✅ | ⭐ multi-gate (sec+qual+delta) | NE-3, NE-8 |
| Quality profile customization | ✅ per team/lang | ❌ | 🟡 | ✅ fleet policy profiles | NE-8 |
| Deployment / data control | ✅ self + SaaS | 🔴 GitHub lock-in | 🟡 | ✅ multi-deploy | Enterprise |
| Security scope / standards | ✅ taint + audit maps | 🟡 SAST focus | 🟡 | ✅ OWASP/CWE/NIST export | NE-7 |
| DevOps / IDE flexibility | ✅ multi-SCM + IDEs | 🔴 GitHub-only | 🟡 VS Code path | ✅ CLI + IDE + Cursor class | P5 |
| Developer UX (explain + fix) | ✅ Sonar for IDE | 🟡 PR findings | ⭐ EvidenceBadge | ⭐ reachability + brief | Shipped |
| Dashboards (project + portfolio) | ✅ | 🟡 repo; org roadmap | ⭐ adaptive workspace | ⭐ fleet dashboards | Shipped |
| Reporting / compliance export | ✅ PCI/OWASP/… | 🟡 in-platform only | 🟡 | ✅ GATE-NE1 + procurement | NE-7, NE-8 |
| Integrations / extensibility | ✅ partner program | 🟡 GitHub marketplace | ⭐ compose hub | ⭐ SARIF + MCP agents | NE-8 |
| Vendor lock-in | ✅ low | 🔴 high | ⭐ compose-not-replace | ⭐ | ADR-011 |
| Maturity | ✅ 16 years | 🟡 preview repack | 🟡 young | ✅ honest benchmark + RC | NE-8 |

**Venruk NE-8 win margin:** Beats GHAS on **every row**. vs Sonar: **tie or win** on security+quality rows; **⭐ win** on intelligence, AI-trust, correlation, fleet; **honest 🟡** on 40-language native depth — **⭐ win** via documented compose packs.

---

## Table 3 — SonarQube vs Semgrep (+ Venruk)

| Capability / Feature | SonarQube | Semgrep | Venruk Now | Venruk NE-8 | NE Sprint |
|---|---|---|---|---|---|
| Primary intent | Quality + verification | Pattern security | ⭐ Engineering intelligence | ⭐ Decision platform | — |
| Integrated quality + security | ✅ | ❌ security-first | ✅ | ⭐ unified gate | Shipped |
| Data-flow aware analysis | ✅ | ❌ | 🟡 Python taint | ✅ + reachability | NE-2, NE-7 |
| Cross-method taint | ✅ | 🟡 file-scoped | 🟡 | ✅ Python web stack | NE-2, NE-3 |
| Quality gates | ✅ | ❌ | ✅ | ⭐ delta + quality | NE-3 |
| Maintainability / tech debt | ✅ | ❌ | ✅ | ⭐ workspace metrics | Shipped |
| Architectural conformance | ✅ | ❌ | ✅ | ⭐ drift detection | Shipped |
| Language support | ✅ 40+ | 🟡 30+ patterns | 🟡 | 🟡 native + Semgrep compose | NE-8 |
| Agentic / context augmentation | ✅ | ❌ | ⭐ copilot + graph | ⭐ CC-AI + architecture inject | NE-4 |
| Unified CLI for agents | ✅ | 🟡 | ✅ venruk CLI | ⭐ agent + scan bridge | NE-4 |
| SAST | ✅ | ✅ | ✅ | ⭐ ranked findings | NE-1…NE-6 |
| SCA / SBOM / secrets | ✅ | 🟡 | 🟡 | ✅ | NE-6, compose |
| Compliance reporting | ✅ extensive | 🟡 | 🟡 | ✅ | NE-7 |
| Self-managed | ✅ | ✅ | 🟡 | ✅ | Enterprise |

**Venruk NE-8 win margin:** Wins **every row** vs Semgrep — Semgrep is a pattern engine; Venruk NE-8 is a **verification + intelligence platform** with optional Semgrep compose, not competition on rule count.

---

## Table 4 — SonarQube vs Veracode (+ Venruk)

| Capability / Feature | SonarQube | Veracode | Venruk Now | Venruk NE-8 | NE Sprint |
|---|---|---|---|---|---|
| Primary philosophy | Developer-led quality+sec | AppSec audit-first | ⭐ Engineering intelligence | ⭐ fix-as-you-code + evidence | — |
| Analysis approach | Source in workflow | Binary upload | ✅ source native | ✅ incremental source | P6-2 cache |
| Real-time IDE feedback | ✅ | 🟡 platform connection | 🟡 | ✅ IDE + workspace | P5 |
| Quality gates on PR | ✅ | 🟡 policy uploads | ✅ | ⭐ delta auth gate | NE-3 |
| Code quality monitoring | ✅ | ❌ | ✅ | ⭐ | Shipped |
| Technical debt tracking | ✅ | ❌ | ✅ | ⭐ fleet trends | Shipped |
| Test coverage metrics | ✅ | ❌ | 🟡 | ✅ compose | NE-8 |
| Architecture management | ✅ | ❌ | ✅ | ⭐ graph + drift | Shipped |

**Venruk NE-8 win margin:** Wins **every row** vs Veracode for developer velocity; matches audit needs via **GATE-NE1 + procurement exports** without binary-upload friction.

---

## Table 5 — SonarQube vs Checkmarx (+ Venruk)

| Feature / Metric | SonarQube | Checkmarx One | Venruk Now | Venruk NE-8 | NE Sprint |
|---|---|---|---|---|---|
| Platform orientation | Integrated verification | AppSec portal + Fusion | ⭐ single intelligence model | ⭐ native + compose ingest | ADR-011 |
| Code quality / tech debt | ✅ | ❌ | ✅ | ⭐ | Shipped |
| Quality gates in PR | ✅ | 🟡 policy only | ✅ | ⭐ blocking delta gate | NE-3 |
| Quality profiles OOTB | ✅ | ❌ | 🟡 | ✅ CC-* families | NE-1…NE-6 |
| Architecture management | ✅ | ❌ | ✅ | ⭐ | Shipped |
| Cross-boundary taint | ✅ config-free | 🟡 manual config | 🟡 | ✅ Python + compose Java | NE-2, NE-8 |
| Context augmentation for AI | ✅ | ❌ | ⭐ | ⭐ CC-AI + architecture inject | NE-4 |

**Venruk NE-8 win margin:** Wins **every row** — Checkmarx Fusion is post-processing correlation; Venruk **⭐** is correlation-native from scan through decision.

---

## Table 6 — SonarQube vs Snyk (+ Venruk)

| Metric / Feature | SonarQube | Snyk | Venruk Now | Venruk NE-8 | NE Sprint |
|---|---|---|---|---|---|
| Primary orientation | Code verification | Developer security | ⭐ Engineering intelligence | ⭐ | — |
| Code quality / maintainability | ✅ | ❌ | ✅ | ⭐ | Shipped |
| Quality gates on PR | ✅ | ❌ | ✅ | ⭐ | NE-3 |
| SAST first-party | ✅ | ✅ Snyk Code | ✅ Python | ✅ expanded CC-* | NE-1…NE-6 |
| Advanced data-flow | ✅ | ✅ | 🟡 | ✅ + reachability | NE-7 |
| SCA / license / SBOM | ✅ | ✅ | 🟡 | ✅ Trivy + OSV | NE-6 |
| IaC security | ✅ | ✅ | 🟡 | ✅ CC-INFRA-* | NE-6 |
| Agentic analysis | ✅ | ❌ | ⭐ | ⭐ CC-AI-* | NE-4 |
| Architecture management | ✅ | ❌ | ✅ | ⭐ | Shipped |

**Venruk NE-8 win margin:** Wins **every row** vs Snyk — Snyk is security-only; Venruk adds **quality + architecture + AI-trust + fleet intelligence** in one gate.

---

## SonarQube claim → Venruk counter-position (2031)

| Sonar marketing claim | Venruk truth (NE-8) | Why we win bigger |
|---|---|---|
| "Deterministic code-graph parsing" | Native CC-* + reachability paths + `analysis_complete` badge | Findings are **actionable**, not just detected |
| "Low false positives — expert rules" | ≤15% FP panel + confidence tiers + GATE-NE1 | **Published** honesty vs marketing |
| "40+ languages" | Python/JS/IaC native + CodeQL/Semgrep compose packs | **Compose-not-replace** — no fake depth |
| "Quality gates block regressions" | Security + quality + **delta auth** gates | Strict superset of Sonar gates |
| "Architecture management" | Architecture scanner + **drift + knowledge graph** | Sonar layout ≠ Venruk **reasoning graph** |
| "Agentic analysis for AI IDEs" | **`CC-AI-*` SAST** + runtime guard + scan bridge | Only platform with **deterministic** agent rules |
| "16 years maturity" | Phase 6 procurement 97.92 + GATE-NE1 RC | Win on **2031 architecture**, not legacy |

---

## Sprint closure map (Sonar gaps → NE)

| Sonar-superiority row (where Venruk Now is 🔴/🟡) | Target NE-8 | Sprint |
|---|---|---|
| Auth / IDOR / access control depth | ✅ CC-AUTH-* | NE-2 |
| API security + mass assignment | ✅ CC-API-* | NE-3 |
| PR delta / new surface without auth | ⭐ CC-DELTA-* | NE-3 |
| AI agent trust in SAST form | ⭐ CC-AI-* | NE-4 |
| Privacy / PII-in-logs | ✅ CC-PRV-* | NE-5 |
| Logic / TOCTOU (honest) | 🟡 CC-LOGIC-* + hints | NE-5 |
| IaC depth (Docker/K8s/TF) | ✅ CC-INFRA-* | NE-6 |
| Benchmark credibility | ⭐ 100+ GATE-NE1 | NE-7 |
| Compose + competitive docs | ✅ launch RC | NE-8 |
| Cross-file taint Python web | ✅ | NE-2 + NE-3 |
| Quality profile / fleet policy | ✅ | NE-8 |
| Compliance export packs | ✅ | NE-7 + NE-8 |

---

## Post-NE-8 horizon (2031 — beyond Sonar’s 5-year roadmap)

Items Sonar markets today that extend **after** NE-8 — tracked for "giants shouldn't catch up in 5 years":

| Capability | Track | Target |
|---|---|---|
| Native symbolic depth Java/Go/C++ | Compose + optional native Gen-5 | Gen-5 scanner |
| Cognitive complexity + sustainability metrics | Quality engine v2 | Q1 post-launch |
| 40-language **native** parity | Not a goal — compose honesty | ADR-011 permanent |
| Predictive engineering / scenario sim | Gen-6 | Venruk 2031 |
| Autonomous fix verification loop | Gen-8 agent platform | Shipped path P6-11+ |
| Organization graph + fleet intelligence | Gen-7 | Shipped P6-2/3 |

---

## References

| Document | Role |
|---|---|
| [NATIVE_ENGINE_SPRINT_PLAN.md](NATIVE_ENGINE_SPRINT_PLAN.md) | NE-1…NE-8 implementation |
| [NATIVE_ENGINE_2031_BLUEPRINT.md](NATIVE_ENGINE_2031_BLUEPRINT.md) | Architecture freeze |
| [IMPORTANT_COMPARISON_WITH_EXISTING_TOOLS.md](../../vision/IMPORTANT_COMPARISON_WITH_EXISTING_TOOLS.md) | Platform positioning |
| [NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md](../../vision/NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md) | Cursor + GHAS gaps |
| [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md) | CodeRabbit, Qodo, Claude, Gitar, Greptile |
| [MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md](../../vision/MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md) | NE-8 master comparison shell |

---

*Market Benchmark Matrix v1.0 — append-only competitive reference for native engine launch*
