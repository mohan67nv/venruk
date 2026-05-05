# PQP-6 Enterprise Remediation Sprint Plan

**Status:** Planning document — consolidates both enterprise CTO reviews (2026-06-27)  
**Source reviews:**
- Review A — Reject-first Fortune 500 CTO audit (score **68/100**, CONDITIONAL POC only)
- Review B — Enterprise CTO product audit (score **72/100**, CONDITIONAL POC only)

**Companion plans:**
- [PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md)
- [PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md](./PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md)
- [PQP6_INFRASTRUCTURE_REMEDIATION_SPRINT_PLAN.md](./PQP6_INFRASTRUCTURE_REMEDIATION_SPRINT_PLAN.md)

**Strategic mandate (product leadership):**
1. **Native scanner baseline depth is the starting point** — enterprises will not buy intelligence-only; Venruk must stand alone on day-one scan quality before layering governance, learning, and copilot.
2. **Open-source integration hub** — composable runners and ingest for Semgrep, CodeQL (SARIF), Trivy, Gitleaks, Checkov, etc. so Venruk strengthens rather than replaces existing toolchain investments.

**Goal:** Close **100%** of enterprise product findings; reach **≥ 75/100** for Team+ POC readiness; **≥ 85/100** before enterprise MSA conversations.

**Duration:** 14 two-week sprints (28 weeks)  
**Team assumption:** 1 product/GTM + 2 scanner engineers + 1 platform engineer + 1 infra engineer (partial)

**Process gate (every sprint):**
1. Scanner benchmark recall/precision delta published for sprint scope  
2. Enterprise buyer checklist updated (what a CTO can say “yes” to today)  
3. No “intelligence-only” GTM claims until ES4 scanner baseline gate passes  
4. Sprint sign-off only when **all** mapped finding IDs for that sprint are ✅ Done  

---

## Review comparison summary

| Dimension | Review A (68) | Review B (72) | Agreement |
|---|---:|---:|---|
| Verdict | CONDITIONAL POC only | CONDITIONAL POC only | **Identical** |
| Product vision | 90 | 92 | **Same thesis** |
| Governance | 85 | 88 | **Strongest moat** |
| Platform engineering | 78 | 82 | **A more conservative** |
| Learning | 70 | 75 | B slightly higher |
| Developer experience | 62 | 65 | **Same gaps (JetBrains, speed)** |
| Enterprise value | 50 | 55 | **Trust + SaaS blockers** |
| Security value | 68 | 70 | **Depth vs governance tradeoff** |
| Copilot | 68 | 72 | **BYOK / DLP concerns identical** |
| Competitive differentiation | 78 | 80 | **Same positioning** |
| Enterprise readiness | (in overall) | 35 explicit | **Both reject MSA today** |
| POC recommendation | 90-day, hard stop day 30 | 90-day, no hard stop | **A stricter** |
| Competitive window | ~18 months | ~18 months | **Identical** |

**Who did better:**
- **Review A** — reject-first framing, explicit CodeQL section, workflow gaps (Jira/ServiceNow), day-30 POC kill switch, product-level infra gap (avoided stale implementation claims).
- **Review B** — explicit **Enterprise readiness 35/100** scorecard, richer stakeholder value props, clearer “what would make me sign” list.

**Staleness note:** Review B **Gap 2** claims zero Dockerfile/K8s/health — **superseded** by infrastructure remediation plan (artifacts exist; hardening tracked as IF-*). Enterprise plan treats ops maturity as **buyer outcome** (managed SaaS, SLA), not code inventory.

**Unified product insight (both reviews + leadership):**
> Venruk wins on **governance + workspace + learning**. Venruk loses deals on **scanner depth + trust + SaaS**.  
> **Fix order:** baseline native depth → OSS composition layer → trust/SaaS → fleet/intelligence upsell.

---

## Strategic architecture — two-layer scan model

```mermaid
flowchart TB
    subgraph layer1 [Layer 1 — Scan Depth START HERE]
        Native[Native Venruk Scanners<br/>SAST Secrets Deps IaC Arch]
        Bench[Detection Benchmark Suite<br/>recall precision SLA]
        Rules[OWASP + language rules<br/>Python JS Java Go]
        Taint[Taint Phase T1]
    end

    subgraph layer2 [Layer 2 — OSS Integration Hub]
        Ingest[Option 1: venruk ingest + SARIF]
        Runners[Option 2: --with trivy semgrep gitleaks]
        Catalog[Integration Catalog<br/>certified adapters]
        Norm[Finding normalization + dedup]
    end

    subgraph layer3 [Layer 3 — Intelligence Moat]
        Corr[Correlation + Graph]
        Gov[Governance Policies]
        Rev[Review Object]
        WS[EngineeringWorkspace]
    end

    Native --> Corr
    Bench --> Native
    Rules --> Native
    Taint --> Native
    Ingest --> Norm
    Runners --> Norm
    Catalog --> Runners
    Norm --> Corr
    Corr --> Gov --> Rev --> WS
```

**Investment split (enterprise sprint plan):**

| Track | % effort | Rationale |
|---|---:|---|
| Native scanner baseline | **40%** | Day-one wedge; both reviews flag as SIGNIFICANT/CRITICAL |
| OSS integration hub | **25%** | Compose vs replace; enterprise already owns Semgrep/Trivy |
| Trust + SaaS + GTM | **25%** | Procurement blockers |
| IDE + copilot packaging | **10%** | Developer adoption after scan credibility |

Reference: [external-integration-strategy.md](../../vision/external-integration-strategy.md) — Option 1 keep, Option 2 build, Option 3 (fork) never.

---

## Finding inventory — complete traceability

| ID | Source | Class | Finding | Sprint | Status |
|---:|---|---|---|---:|---|
| ENT-ST-1 | Leadership | Strategic | Scanner baseline must precede intelligence-only GTM | ES0 | Open |
| ENT-ST-2 | Leadership | Strategic | OSS integration hub as composable strength, not afterthought | ES0 | Open |
| ENT-CR-1 | Both | RC1 | No managed SaaS offering | ES10 | Open |
| ENT-CR-2 | Both | RC1 | Zero market presence (references, SOC 2, pricing) | ES11 | Open |
| ENT-CR-3 | Both | RC1 | Scanner depth cannot replace Sonar/Semgrep/CodeQL today | ES1–ES4 | Open |
| ENT-CR-4 | Both | RC1 | Missing Java + Go first-class language support | ES3 | Open |
| ENT-CR-5 | Both + ST-2 | RC1 | External OSS tools not productized as integration hub | ES4–ES5 | Open |
| ENT-CR-6 | Both | RC1 | JetBrains IDE scaffold-only (~60% backend devs) | ES9 | Open |
| ENT-CR-7 | Both | RC1 | Copilot BYOK only; no enterprise LLM governance | ES10 | Open |
| ENT-CR-8 | Both | RC1 | No SOC 2 Type II / third-party pen test | ES11 | Open |
| ENT-CR-9 | Both | RC1 | No public pricing / volume discount model | ES11 | Open |
| ENT-CR-10 | A | RC1 | DORA metrics are proxies — leadership credibility risk | ES12 | Open |
| ENT-MJ-1 | B | V1 | SSO/OIDC designed, not buyer-ready | ES10 | Open |
| ENT-MJ-2 | B | V1 | API authentication + tenant isolation not enforced | ES10 | Open |
| ENT-MJ-3 | Both | V1 | No published performance benchmarks (monorepo / fleet) | ES8 | Open |
| ENT-MJ-4 | A | V1 | Migration friction — suppressions/baselines don't transfer | ES5 | Open |
| ENT-MJ-5 | Both | V1 | Learning cold start (30+ scans) — POC value delayed | ES12 | Open |
| ENT-MJ-6 | A | V1 | No Jira/ServiceNow/Linear deep workflow integration | ES12 | Open |
| ENT-MJ-7 | Both | V1 | Self-hosted ops burden — platform teams won't deploy without SaaS | ES10 | Open |
| ENT-SC-1 | Vision doc | V1 | Native SAST ~3 rules — insufficient baseline | ES1 | Open |
| ENT-SC-2 | Vision doc | V1 | No detection benchmark suite (recall/precision) | ES1 | Open |
| ENT-SC-3 | Vision doc | V1 | No taint tracking — injection class gaps | ES2 | Open |
| ENT-SC-4 | Vision doc | V1 | Option 2 runners (`--with trivy`) not shipped | ES4 | Open |
| ENT-SC-5 | Both | V1 | No published scanner comparison vs Bandit/Semgrep | ES8 | Open |
| ENT-SC-6 | Both | V1 | Dependency intel OSV-only — not Snyk-class | ES6 | Open |
| ENT-SG-1 | Both | V1.1 | 18-month competitive window — governance may commoditize | ES0 | Open |
| ENT-SG-2 | Both | V1.1 | "Yet another tool" fatigue — must prove consolidation ROI | ES12 | Open |
| ENT-SG-3 | Both | V1.1 | Secrets scanner not benchmarked vs Gitleaks publicly | ES8 | Open |
| ENT-SG-4 | B | V1.1 | No customer success portal / TAM model | ES11 | Open |
| ENT-SG-5 | B | V1.1 | Air-gapped dashboard + copilot incomplete | ES10 | Open |
| ENT-SG-6 | B | V1.1 | Audit log export — no central compliance pipeline | ES11 | Open |
| ENT-L-1 | B | Low | Review B Gap 2 stale (zero Docker/K8s) | ES0 | **Superseded → IF plan** |
| ENT-L-2 | A | Low | Policy vs governance product story ambiguous | ES7 | Open |
| ENT-L-3 | Both | Low | No Semgrep/CodeQL “compose not replace” sales playbook | ES5 | Open |

**Totals:** 35 tracked items — 1 superseded, 34 to implement.

---

## Epic map

| Epic ID | Name | Closes findings | Sprints |
|---|---|---|---:|
| **ER-E0** | Enterprise baseline + scanner strategy ADR | ENT-ST-1, ENT-ST-2, ENT-SG-1, ENT-L-1 | ES0 |
| **ER-E1** | Detection benchmark suite + OWASP rule pack v1 | ENT-SC-1, ENT-SC-2, ENT-CR-3 (partial) | ES1 |
| **ER-E2** | SAST taint tracking Phase T1 | ENT-SC-3, ENT-CR-3 (partial) | ES2 |
| **ER-E3** | Java + Go scanner foundations | ENT-CR-4, ENT-CR-3 (partial) | ES3 |
| **ER-E4** | OSS integration hub — Option 2 runners | ENT-SC-4, ENT-CR-5, ENT-ST-2 | ES4 |
| **ER-E5** | SARIF normalization + migration/import | ENT-MJ-4, ENT-L-3, ENT-CR-5 | ES5 |
| **ER-E6** | Supply-chain depth (SBOM + advisory feeds) | ENT-SC-6 | ES6 |
| **ER-E7** | Governance product clarity + policy marketplace seed | ENT-L-2 | ES7 |
| **ER-E8** | Published scanner + platform benchmarks | ENT-MJ-3, ENT-SC-5, ENT-SG-3 | ES8 |
| **ER-E9** | JetBrains IDE functional MVP | ENT-CR-6 | ES9 |
| **ER-E10** | Managed SaaS MVP + identity + LLM governance | ENT-CR-1, ENT-CR-7, ENT-MJ-1/2, ENT-MJ-7, ENT-SG-5 | ES10 |
| **ER-E11** | Trust + GTM (SOC 2, pricing, references) | ENT-CR-2, ENT-CR-8, ENT-CR-9, ENT-SG-4, ENT-SG-6 | ES11 |
| **ER-E12** | Enterprise sign-off + POC kit + workflow integrations | ENT-CR-10, ENT-MJ-5/6, ENT-SG-2 | ES12 |
| **ER-E13** | 100% sign-off + PQP-6 re-qualification | All | ES13–ES14 |

---

## Dependency graph

```mermaid
flowchart TB
    ES0[ES0 Strategy ADR]
    ES1[ES1 Benchmark + OWASP v1]
    ES2[ES2 Taint T1]
    ES3[ES3 Java Go]
    ES4[ES4 OSS runners]
    ES5[ES5 SARIF import]
    ES6[ES6 Supply chain]
    ES7[ES7 Governance clarity]
    ES8[ES8 Published benchmarks]
    ES9[ES9 JetBrains]
    ES10[ES10 SaaS + LLM gov]
    ES11[ES11 Trust GTM]
    ES12[ES12 POC kit]
    ES13[ES13 Sign-off]

    ES0 --> ES1
    ES1 --> ES2
    ES1 --> ES4
    ES2 --> ES3
    ES3 --> ES8
    ES4 --> ES5
    ES5 --> ES8
    ES1 --> ES6
    ES7 --> ES12
    ES8 --> ES11
    ES9 --> ES12
    ES10 --> ES11
    ES11 --> ES12
    ES12 --> ES13
```

**Hard gate:** **ES4 Scanner Baseline Gate** — native recall ≥ 60% on OWASP benchmark **OR** native + OSS composed recall ≥ 80% with ≤ 5% FP delta vs Semgrep alone on same corpus. No enterprise POC marketing until this gate passes.

---

## Pre-sprint entry gates

| Gate | Required | Blocks |
|---|---|---|
| Both CTO reviews acknowledged | Finding matrix above | All |
| [external-integration-strategy.md](../../vision/external-integration-strategy.md) ratified | Option 1/2/3 policy | ES4+ |
| Infrastructure IS3 (dashboard auth) in progress | SaaS security story | ES10 |
| `make check` green | Baseline | ES1 |

---

## Sprint ES0 (Weeks 1–2) — Enterprise strategy + scanner-first ADR

**Epic:** ER-E0  
**Goal:** Lock product sequencing — **scanner baseline before intelligence upsell**; ratify OSS hub architecture.

| Task | Deliverable | Finding IDs |
|---|---|---|
| Publish ADR: Scanner Baseline First | `docs/adr/ADR-010-scanner-baseline-first.md` | ENT-ST-1 |
| Publish ADR: OSS Integration Hub | `docs/adr/ADR-011-oss-integration-hub.md` | ENT-ST-2, ENT-CR-5 |
| Define **Scanner Depth Scorecard** (languages, rules, recall, SLA) | `docs/enterprise/SCANNER_DEPTH_SCORECARD.md` | ENT-CR-3 |
| Define **Integration Catalog** schema (tool, version, formats, cert status) | `docs/enterprise/INTEGRATION_CATALOG.md` | ENT-ST-2 |
| Reconcile Review B Gap 2 → point to IF plan | Note in this doc § Staleness | ENT-L-1 |
| Competitive window tracker (GitHub policy-as-code, Semgrep org features) | `docs/enterprise/COMPETITIVE_WINDOW.md` | ENT-SG-1 |

**Exit criteria:**
- [ ] Leadership sign-off on 40/25/25/10 investment split
- [ ] ES4 gate metrics defined and agreed
- [ ] GTM forbidden phrases list (“replaces Sonar”) until ES8 benchmarks published

---

## Sprint ES1 (Weeks 3–4) — Detection benchmark suite + OWASP pack v1

**Epic:** ER-E1  
**Goal:** Make scanner quality **measurable and sprint-trackable**.

| Task | Deliverable | Finding IDs |
|---|---|---|
| Vulnerable sample corpus (OWASP + Juliet subset) | `tests/benchmark/scanner/vulnerable_samples/` | ENT-SC-2 |
| Benchmark harness: expected vs found, precision, recall | `tests/benchmark/scanner/run_benchmark.py` | ENT-SC-2 |
| OWASP Top 10 pattern rules (Python): path traversal, SSRF, deserialization, XXE, weak crypto, open redirect | `src/venruk/scanners/sast/rules/` | ENT-SC-1 |
| Extend secrets patterns; baseline vs Gitleaks fixture set | `tests/benchmark/scanner/secrets/` | ENT-SG-3 (seed) |
| CI gate: benchmark runs on PR; fails on recall regression | `.github/workflows/scanner-benchmark.yml` | ENT-SC-2 |
| Document baseline v1 scores (honest, public-internal) | `docs/enterprise/SCANNER_BASELINE_V1.md` | ENT-CR-3 |

**Target metrics (v1):**
- SAST recall ≥ **40%** on OWASP Python corpus (from ~25% today)
- Precision ≥ **95%** (no FP regression)
- Secrets recall ≥ **90%** on Gitleaks-equivalent fixtures

**Exit criteria:**
- [ ] Benchmark CI green with published v1 numbers
- [ ] ≥ 12 active SAST rules (from ~3)

---

## Sprint ES2 (Weeks 5–6) — SAST taint tracking Phase T1

**Epic:** ER-E2  
**Goal:** Close injection class gaps pattern matching misses.

| Task | Deliverable | Finding IDs |
|---|---|---|
| Local single-function taint engine (source → sink) | `src/venruk/scanners/sast/taint/` | ENT-SC-3 |
| Taint rules: SQLi, command injection, path injection | taint rule pack | ENT-SC-3 |
| Benchmark delta report: recall lift from taint | update `SCANNER_BASELINE_V1.md` → v2 | ENT-CR-3 |
| Developer docs: how taint findings appear in Review | `docs/scanners/taint-tracking.md` | — |

**Target metrics (v2):**
- SAST recall ≥ **60%** on same corpus (+20pp from taint)

**Exit criteria:**
- [ ] T1 taint live for Python
- [ ] Benchmark shows measurable recall lift

---

## Sprint ES3 (Weeks 7–8) — Java + Go scanner foundations

**Epic:** ER-E3  
**Goal:** Cover Fortune 500 backend stacks both reviews flag as blockers.

| Task | Deliverable | Finding IDs |
|---|---|---|
| Tree-sitter Java parser wiring + injection rule pack | `src/venruk/scanners/sast/rules/injection_java.py` | ENT-CR-4 |
| Tree-sitter Go parser wiring + injection rule pack | `src/venruk/scanners/sast/rules/injection_go.py` | ENT-CR-4 |
| Java/Go benchmark fixtures (minimal vulnerable samples) | `tests/benchmark/scanner/java/`, `go/` | ENT-CR-4 |
| Language matrix in Scanner Depth Scorecard | update scorecard | ENT-CR-3 |

**Target metrics:**
- Java + Go: ≥ 8 rules each, recall ≥ **35%** on starter corpus (honest baseline)

**Exit criteria:**
- [ ] `venruk scan` produces findings on Java and Go sample repos
- [ ] Scorecard lists Java/Go as **beta** (not GA)

---

## Sprint ES4 (Weeks 9–10) — OSS integration hub (Option 2 runners)

**Epic:** ER-E4  
**Goal:** **Compose, don't replace** — one command runs Venruk + best-in-class OSS scanners.

| Task | Deliverable | Finding IDs |
|---|---|---|
| `TrivyRunner`, `SemgrepRunner`, `GitleaksRunner` | `src/venruk/scanners/external/runners/` | ENT-SC-4 |
| CLI: `venruk scan . --with trivy,semgrep,gitleaks` | CLI + config in `.venruk.yml` | ENT-SC-4 |
| Pre-scan runner stage in ScannerStage | `src/venruk/stages/scanning.py` | ENT-SC-4 |
| Integration Catalog v1 (3 certified tools) | `docs/enterprise/INTEGRATION_CATALOG.md` | ENT-ST-2, ENT-CR-5 |
| Finding attribution: `scanner=external-semgrep` preserved through correlation | correlation tests | ENT-CR-5 |
| **ES4 Scanner Baseline Gate evaluation** | gate report | ENT-CR-3, ENT-ST-1 |

**Certified integrations (v1):**

| Tool | Mode | Format |
|---|---|---|
| Trivy | Option 2 runner | JSON |
| Semgrep | Option 2 runner | JSON |
| Gitleaks | Option 2 runner | JSON |
| CodeQL | Option 1 ingest | SARIF |
| Checkov | Option 1 ingest | SARIF/JSON |
| SonarQube | Option 1 ingest | SARIF |

**Exit criteria:**
- [ ] `--with` runners work when tool installed; graceful skip when not
- [ ] **ES4 gate passed** (native ≥60% OR composed ≥80%)
- [ ] Integration Catalog published for sales/POC

---

## Sprint ES5 (Weeks 11–12) — SARIF normalization + migration tooling

**Epic:** ER-E5  
**Goal:** Reduce migration friction; import enterprise investments.

| Task | Deliverable | Finding IDs |
|---|---|---|
| Unified SARIF normalizer (CodeQL, Sonar, Semgrep SARIF) | `src/venruk/scanners/external/sarif_normalizer.py` | ENT-MJ-4 |
| `venruk import-baseline` — ingest Sonar/Semgrep suppressions | CLI command | ENT-MJ-4 |
| `venruk ingest` docs + CI examples for GHAS/CodeQL | `docs/enterprise/compose-with-codeql.md` | ENT-L-3 |
| Sales playbook: **Compose Not Replace** | `docs/enterprise/sales/COMPOSE_NOT_REPLACE.md` | ENT-L-3, ENT-SG-2 |
| Dedup tests: same CVE from Trivy + native deps → one finding | unit tests | ENT-CR-5 |

**Exit criteria:**
- [ ] CodeQL SARIF → Review pipeline demo documented
- [ ] Baseline import reduces repeated findings in POC repos

---

## Sprint ES6 (Weeks 13–14) — Supply-chain depth

**Epic:** ER-E6  
**Goal:** Narrow Snyk gap for dependency narrative (not full replacement).

| Task | Deliverable | Finding IDs |
|---|---|---|
| Advisory feed aggregation (OSV + GitHub Advisory + optional NVD) | dependency enricher | ENT-SC-6 |
| SBOM CycloneDX export hardened; license policy examples | SBOM docs | ENT-SC-6 |
| Container/registry scan story via Trivy composed mode | integration doc | ENT-SC-6 |
| Honest comparison doc: Venruk vs Snyk dependency intel | `docs/enterprise/vs-snyk-deps.md` | ENT-SC-6 |

**Exit criteria:**
- [ ] Dependency findings cite advisory source + CVSS
- [ ] Composed Trivy + native SBOM acceptable for POC supply-chain gate

---

## Sprint ES7 (Weeks 15–16) — Governance product clarity

**Epic:** ER-E7  
**Goal:** Governance remains moat — product story must be crisp.

| Task | Deliverable | Finding IDs |
|---|---|---|
| Product doc: policy types, outcomes, override workflow | `docs/enterprise/GOVERNANCE_BUYER_GUIDE.md` | ENT-L-2 |
| Resolve policy vs governance naming in user-facing docs | docs pass | ENT-L-2 |
| 3 POC policy templates (security, license, architecture) | `examples/policies/` | — |
| Governance ROI calculator for POC (FP fatigue reduction) | spreadsheet / doc | ENT-SG-2 |

**Exit criteria:**
- [ ] CISO-readable governance one-pager
- [ ] No internal `policy/` vs `governance/` confusion in buyer docs

---

## Sprint ES8 (Weeks 17–18) — Published benchmarks (scanner + platform)

**Epic:** ER-E8  
**Goal:** Answer CTO question #4 from both reviews — prove scale and depth.

| Task | Deliverable | Finding IDs |
|---|---|---|
| Monorepo benchmark (50K files target) — scan SLA | `docs/enterprise/benchmarks/MONOREPO.md` | ENT-MJ-3 |
| Composed vs native vs Semgrep-only comparison table | `docs/enterprise/benchmarks/SCANNER_COMPARISON.md` | ENT-SC-5 |
| Secrets: Venruk vs Gitleaks benchmark publish | benchmark doc | ENT-SG-3 |
| Fleet load test summary (link IF plan IS11) | cross-ref | ENT-MJ-3 |

**Exit criteria:**
- [ ] Public-facing benchmark page (even if “internal preview”)
- [ ] Honest “where we win / where we compose” table

---

## Sprint ES9 (Weeks 19–20) — JetBrains IDE MVP

**Epic:** ER-E9  
**Goal:** Serve ~60% of enterprise backend developers.

| Task | Deliverable | Finding IDs |
|---|---|---|
| IntelliJ plugin: show findings, run explain, link to Review | `integrations/jetbrains/` | ENT-CR-6 |
| Capability registry: mark JetBrains **active** (not scaffold) | capability inventory | ENT-CR-6 |
| Parity matrix: VS Code vs JetBrains features | doc | ENT-CR-6 |

**Exit criteria:**
- [ ] JetBrains plugin installable; displays findings from local scan
- [ ] Status **beta** in catalog

---

## Sprint ES10 (Weeks 21–22) — Managed SaaS MVP + LLM governance

**Epic:** ER-E10  
**Goal:** Remove #1 enterprise blocker — “give me a URL, not pip install.”

| Task | Deliverable | Finding IDs |
|---|---|---|
| Managed SaaS tenant MVP (depends on IF IS10) | SaaS deployment guide | ENT-CR-1, ENT-MJ-7 |
| Production SSO/OIDC path documented for buyers | SSO guide | ENT-MJ-1 |
| API auth + tenant isolation buyer attestation | security whitepaper | ENT-MJ-2 |
| Copilot: local-model default; BYOK optional | config + docs | ENT-CR-7 |
| LLM governance: retention, PII redaction, cost caps | `ConversationPolicy` product doc | ENT-CR-7 |
| Air-gapped mode doc: CLI + local LLM + offline dashboard path | `docs/enterprise/air-gapped.md` | ENT-SG-5 |

**Exit criteria:**
- [ ] SaaS POC environment available for 90-day trials
- [ ] Security team FAQ for “where does code go?”

---

## Sprint ES11 (Weeks 23–24) — Trust + GTM

**Epic:** ER-E11  
**Goal:** Close procurement blockers.

| Task | Deliverable | Finding IDs |
|---|---|---|
| SOC 2 Type II readiness program kickoff (observation period) | trust center stub | ENT-CR-8 |
| Third-party pen test scheduled / report | security page | ENT-CR-8 |
| Public pricing page (Team / Organization / Enterprise) | website / docs | ENT-CR-9 |
| Customer zero case study template + first design partner | GTM doc | ENT-CR-2 |
| Audit log export pipeline for compliance | product feature | ENT-SG-6 |
| Customer success / support SLA definition | `docs/enterprise/SUPPORT_SLA.md` | ENT-SG-4 |

**Exit criteria:**
- [ ] Pricing published
- [ ] Trust center live with SOC 2 roadmap dates
- [ ] ≥ 1 design partner LOI or public logo

---

## Sprint ES12 (Weeks 25–26) — POC kit + workflow extensions

**Epic:** ER-E12  
**Goal:** Everything a Fortune 500 needs to run the 90-day POC both reviews recommend.

| Task | Deliverable | Finding IDs |
|---|---|---|
| **POC Playbook** (2–3 teams, success metrics, day-30 kill switch) | `docs/enterprise/POC_PLAYBOOK.md` | ENT-SG-2, Review A |
| DORA labeling: “proxy metrics” honest UX | dashboard copy + docs | ENT-CR-10 |
| Learning cold-start expectations doc (30-scan minimum) | POC appendix | ENT-MJ-5 |
| Jira/Linear webhook export for findings (MVP) | integration | ENT-MJ-6 |
| Tool consolidation ROI worksheet | GTM | ENT-SG-2 |

**POC success metrics (from both reviews):**

| Metric | Target |
|---|---|
| PR review fatigue on governed findings | −30% |
| Developer NPS on explain/impact | ≥ +20 |
| False positives vs Semgrep baseline | ≤ +10% |
| Dashboard replaces manual quarterly review | Yes (EM pilot) |
| Day-30 governance value | Hard stop if no signal |

**Exit criteria:**
- [ ] POC kit downloadable by sales/platform team
- [ ] Honest DORA labeling shipped

---

## Sprint ES13–ES14 (Weeks 27–28) — Sign-off + PQP re-qualification

**Epic:** ER-E13  
**Goal:** Enterprise readiness **68–72 → ≥ 85/100**.

| Task | Deliverable |
|---|---|
| Re-run PQP-6 enterprise CTO prompt (both models) | `results-v4/CTO_PRODUCT_REVIEW.md` |
| Enterprise clearance doc | `PQP6_ENTERPRISE_CLEARANCE.md` |
| Master rollup update | 5-plan coordination |
| Scanner Depth Scorecard final | all languages + composed modes |

**Target scores:**

| Profile | Target |
|---|---:|
| Team+ POC readiness | ≥ 75/100 |
| Enterprise MSA conversation | ≥ 85/100 |

**Exit criteria:**
- [ ] All 34 finding IDs → ✅ Done
- [ ] ES4 gate remains green (no regression)
- [ ] Both CTO reviews would score ≥ 80 on enterprise readiness dimension

---

## Sprint summary

| Sprint | Weeks | Focus | Findings closed |
|---|---:|---|---:|
| ES0 | 1–2 | Strategy ADR + scanner-first mandate | 4 |
| ES1 | 3–4 | **Benchmark suite + OWASP v1** | 5 |
| ES2 | 5–6 | **Taint tracking T1** | 3 |
| ES3 | 7–8 | **Java + Go foundations** | 3 |
| ES4 | 9–10 | **OSS integration hub (runners)** + ES4 gate | 5 |
| ES5 | 11–12 | SARIF import + migration | 5 |
| ES6 | 13–14 | Supply-chain depth | 2 |
| ES7 | 15–16 | Governance buyer clarity | 2 |
| ES8 | 17–18 | Published benchmarks | 4 |
| ES9 | 19–20 | JetBrains MVP | 1 |
| ES10 | 21–22 | SaaS + LLM governance | 6 |
| ES11 | 23–24 | Trust + GTM | 5 |
| ES12 | 25–26 | POC kit + workflows | 4 |
| ES13–14 | 27–28 | Sign-off + re-qual | All |

---

## Master plan coordination (all 5 plans)

| Plan | Sprints | Weeks | Can start |
|---|---:|---:|---|
| Implementation (IR) | 10 | 20 | Immediately |
| Architecture (AR) | 12 | 24 | Immediately |
| Infrastructure (IF) | 12 | 26 | Immediately |
| **Enterprise (ENT)** | **14** | **28** | **ES0 immediately; ES10 after IS3** |
| PQP re-qualification | — | — | After all four |

**Sync points:**

| Enterprise | Depends on | Reason |
|---|---|---|
| ES4 `--with` runners | IR S2 (orchestrator), scanner stage stable | Correct finding attribution |
| ES5 SARIF import | IR plugin parity | External findings in prod path |
| ES8 fleet benchmarks | IF IS11 | 500-repo load proof |
| ES10 SaaS MVP | IF IS3 + IS10 | Auth + tenant persistence |
| ES11 SOC 2 | IF IS12 | Security controls in prod |
| ES1 benchmark CI | IR S1 (`make check` in CI) | Regression gate |

**Rule:** Do not launch enterprise **MSA** sales motion until **ES4 gate + ES10 SaaS + ES11 trust** complete.

---

## Non-breaking rules

1. **Scanner baseline before intelligence GTM** — no “replace Sonar” claims until ES8  
2. **Compose not replace** — CodeQL/Semgrep/Trivy are partners in Integration Catalog  
3. **Never fork OSS scanners** (Option 3) — adapters and rule-study only  
4. **Honest benchmarks** — publish recall **and** precision; no marketing-only numbers  
5. **Java/Go ship as beta** until ES8 benchmark proves ≥ 35% recall  
6. **POC before MSA** — both CTO reviews unanimous  

---

## Scanner Depth Scorecard (living — target by ES14)

| Dimension | Today (est.) | ES4 gate | ES14 target |
|---|---:|---:|---:|
| Active SAST rules (Python) | ~3 | ≥ 12 | ≥ 25 |
| OWASP corpus recall (Python, native) | ~25% | ≥ 60% | ≥ 75% |
| OWASP corpus recall (composed) | N/A | ≥ 80% | ≥ 90% |
| Precision (all native) | ~100% | ≥ 95% | ≥ 95% |
| Languages (production) | Py, JS/TS | + Java/Go beta | + Java/Go GA |
| Certified OSS integrations | 1 (ingest) | 3 runners + SARIF | 6+ |
| Monorepo scan SLA (50K files) | Unpublished | — | < 10 min composed |
| Secrets vs Gitleaks recall | Unpublished | — | ≥ 95% |

---

## Integration Catalog (living — target by ES14)

| Tool | Option 1 ingest | Option 2 runner | Certified | Sprint |
|---|---|---|---|---:|
| Trivy | ✓ | **Build ES4** | ES4 | ES4 |
| Semgrep | ✓ | **Build ES4** | ES4 | ES4 |
| Gitleaks | ✓ | **Build ES4** | ES4 | ES4 |
| CodeQL (SARIF) | **Build ES5** | — | ES5 | ES5 |
| Checkov | **Build ES5** | — | ES5 | ES5 |
| SonarQube (SARIF) | **Build ES5** | — | ES5 | ES5 |
| Bandit (JSON) | ES6+ | — | Backlog | — |
| OSV-Scanner | ES6+ | Optional | Backlog | — |

**Product principle:** Venruk native baseline must be **credible alone**; OSS integrations make it **competitive with best-in-class** without forking or false replacement claims.

---

## Final sign-off checklist

- [ ] Scanner Baseline First ADR + OSS Hub ADR published  
- [ ] Benchmark CI green; v2+ recall targets met  
- [ ] ES4 gate passed (native or composed)  
- [ ] `--with trivy,semgrep,gitleaks` shipped  
- [ ] CodeQL/Sonar SARIF import documented  
- [ ] Java + Go beta scanning live  
- [ ] Published scanner + monorepo benchmarks  
- [ ] JetBrains plugin beta  
- [ ] SaaS POC environment + SSO  
- [ ] LLM governance FAQ + local default  
- [ ] Pricing page + trust center + SOC 2 in progress  
- [ ] POC playbook with day-30 kill switch  
- [ ] Enterprise score ≥ 75 (POC) / ≥ 85 (MSA conversation)  
- [ ] All 34 finding IDs ✅ Done  

---

## References

- [CTO Product Review A](./results-v1/CTO_PRODUCT_REVIEW.md) — 68/100  
- [CTO Product Review B](./results/v3/CTO_PRODUCT_REVIEW.md) — 72/100  
- [External Scanner Integration Strategy](../../vision/external-integration-strategy.md)  
- [Phase 5 Competitive Benchmark](../../architecture/03-integration/phase5/PHASE5_COMPETITIVE_BENCHMARK.md)  
- [PRODUCT_TIER_AND_ACCESS_MODEL.md](../../architecture/04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md)  

**Target:** Enterprise purchase readiness **68–72 → ≥ 85/100** with **scanner baseline + OSS hub as foundation**.
