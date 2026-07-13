# NATIVE-ENGINE-2031 Blueprint — Venruk Native Scan Intelligence v2.0

**Version:** 1.0.0 (frozen at NE-1)  
**Status:** ✅ **Frozen** — NE-1 blueprint freeze complete  
**Governs:** Sprints NE-1 through NE-8  
**Launch target:** ~16 weeks from NE-1 start  
**Assessment:** [NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md](../../vision/NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md)

> **Product from the future:** Venruk does not win by cloning CodeQL. Venruk wins by **trustable, reachable, evidence-native security intelligence** — deterministic rules where we lead, compose where giants lead, AI-trust rules nobody else has in SAST form.

---

## Executive summary

Phase 6 made Venruk **procurement-complete** (97.92/100). The **native scan engine** remains the credibility wedge (ADR-010). This blueprint closes every **🔴 gap vs Cursor Security Taxonomy** while preserving compose-not-replace (ADR-011).

**Launch score target (native security engine):**

| Metric | Today | Launch (NE-8) |
|---|---:|---:|
| Native security engine score | 5.8/10 | **8.5/10** |
| Cursor Taxonomy A (6 categories) | 2 Strong, 4 Gap | **5 Strong, 1 Partial** |
| Cursor Taxonomy B (7 categories) | Mostly Gap | **4 Strong, 2 Partial, 1 Unique** |
| OWASP Python corpus | 16 samples | **100+ samples** |
| Native recall (Python) | 100% of 16 | **≥90% of 100** |
| FP rate (pilot panel) | Unpublished | **≤15%** |
| Scan SLA (large monorepo) | <5 min | **<5 min** (maintain) |
| Reachability on CRITICAL | GA-3A capped | **≥80% attach rate** |

---

## Architectural goals (2031 lens)

| ID | Goal | Success measure |
|---|---|---|
| G1 | **Trustable findings** | Every CRITICAL has reachability path or explicit `analysis_complete=false` badge |
| G2 | **Category-complete native** | Match or exceed Cursor PR check categories on Python + JS |
| G3 | **AI-native security** | First `CC-AI-*` SAST family — agent trust as scan rules, not only runtime |
| G4 | **Delta-aware PR gates** | New API surface without auth fails CI — Cursor "API & RPC Privilege" parity |
| G5 | **Honest benchmarks** | 100+ corpus, published recall/FP — no 16-sample marketing |
| G6 | **Fast + efficient** | Incremental scan cache (P6-2); new rules must not breach SLA |
| G7 | **Compose where needed** | Java/Go depth via CodeQL/Semgrep packs — documented, not faked |

---

## Rule namespace extension (frozen at NE-1)

Existing: `CC-INJ`, `CC-TNT`, `CC-CRY`, `CC-IMP`, `CC-CFG`, `CC-TLS`, `CC-WEB`, `CC-JS`, `SEC-`, `CONFIG-`, `DEP-`, `DOCKER-`, `K8S-`, `IAC-TF-`

**New families (NE-2 … NE-6):**

| Prefix | Category | Sprint | Min rules (Python) |
|---|---|---|---|
| `CC-AUTH-*` | Authentication & authorization | NE-2 | 10 |
| `CC-API-*` | API security | NE-3 | 8 |
| `CC-DELTA-*` | PR delta / new surface | NE-3 | 4 (gate logic) |
| `CC-AI-*` | AI & agent trust boundaries | NE-4 | 10 |
| `CC-PRV-*` | Privacy & data handling | NE-5 | 8 |
| `CC-LOGIC-*` | Logic flaws (high-confidence only) | NE-5 | 6 |
| `CC-INFRA-*` | Infrastructure & configuration (unified) | NE-6 | 15 |
| `CC-HDR-*` | Header / response injection | NE-1 | 4 |

Each rule carries: CWE, OWASP, confidence tier, reachability hook, EvidenceBadge contract.

---

## Layer model (unchanged — ADR-010/011)

```text
Layer 1 — Native Venruk rules (this blueprint)
Layer 2 — OSS compose (--with semgrep,trivy,gitleaks + SARIF/CodeQL ingest)
Layer 3 — Intelligence (reachability, dedup, policy, workspace, evidence)
```

**2031 addition:** Layer 1 rules emit **structured evidence fields** consumed by Layer 3 — not plain strings.

---

## Cursor taxonomy coverage map (launch target)

| Cursor category | NE sprint | Launch status |
|---|---|---|
| Authentication & Authorization | NE-2 | ✅ Strong (Python); 🟡 JS |
| Injection | NE-1 (extend) | ✅ Strong |
| Logic Flaws | NE-5 | 🟡 Pattern + intelligence hints |
| API Security | NE-3 | ✅ Strong (Python web) |
| Cryptography & Secrets | maintain | ✅ Strong |
| Infrastructure & Configuration | NE-6 | ✅ Strong (IaC packs) |
| AI & Agent Trust Boundaries | NE-4 | ⭐ Unique native SAST |
| Filesystem & Resource Access | NE-1 + NE-5 | ✅ Strong |
| Privacy & Data Handling | NE-5 | ✅ Strong (scan rules) |
| Product & Platform Patterns | NE-3 + NE-6 | 🟡 Partial |
| API & RPC Privilege (delta) | NE-3 | ✅ PR gate |
| Config & Template Injection | NE-1 + existing SSTI | ✅ Strong |

---

## Non-goals (launch)

- Replacing CodeQL on Java/Go dataflow depth
- Full symbolic execution for business logic
- 10,000 Semgrep-parity rules
- Claiming "zero false positives"

---

## Process gate (every NE sprint)

1. Reject-first audit vs this blueprint → numbered omission list  
2. Implement RC1 only for sprint scope  
3. Add corpus samples **before** marking rules done  
4. Publish benchmark delta in `native_engine/evidence/ne-N-*.json`  
5. Re-audit until zero omissions before sprint sign-off  

---

## Related documents

| Document | Role |
|---|---|
| [NATIVE_ENGINE_SPRINT_PLAN.md](NATIVE_ENGINE_SPRINT_PLAN.md) | Sprint NE-1…NE-8 breakdown |
| [NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md](../../vision/NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md) | Gap analysis |
| [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md) | SonarQube + full field comparison |
| [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md) | CodeRabbit, Qodo, Claude, Gitar, Greptile |
| [MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md](../../vision/MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md) | NE-8 master comparison shell |
| [IMPORTANT_COMPARISON_WITH_EXISTING_TOOLS.md](../../vision/IMPORTANT_COMPARISON_WITH_EXISTING_TOOLS.md) | Platform positioning |
| [ADR-010](../../adr/ADR-010-scanner-baseline-first.md) | Baseline first |
| [ADR-011](../../adr/ADR-011-oss-integration-hub.md) | Compose not replace |
| [SECURITY_STANDARD.md](../../standards/trust/SECURITY_STANDARD.md) | AI threat model |

---

*NATIVE-ENGINE-2031 v1.0.0 — draft for NE-1 freeze*

---

## Appendix A — Market benchmark supremacy (SonarQube lens)

**Full matrix:** [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md)

SonarSource positions SonarQube as the independent verification leader vs GHAS, Semgrep, Veracode, Checkmarx, and Snyk. Venruk NE-8 must **beat every competitor on every row that appears in those tables** — via native depth where we lead, compose where giants lead, and **⭐ intelligence dimensions** no point scanner ships.

### Extended architectural goals (competitive)

| ID | Goal | Success measure | vs Sonar |
|---|---|---|---|
| G8 | **Strict superset verification** | Every Sonar security row ✅ or ⭐ at NE-8 | Match + delta auth + AI-trust |
| G9 | **Published benchmark superiority** | 100+ corpus, FP ≤15%, GATE-NE1 public | Honesty Sonar doesn't publish |
| G10 | **Compose-not-replace honesty** | CodeQL/Semgrep packs documented per language | No fake 40-language claims |
| G11 | **Decision layer moat** | Reachability + dedup + fleet on every gate | Sonar has no correlation layer |
| G12 | **2031 unreachable gap** | CC-AI-* + workspace + Gen-5+ roadmap | 5-year lead on AI-native verification |

### Sonar taxonomy → blueprint coverage (launch)

| Sonar competitive row | Venruk Now | NE-8 blueprint target | Primary sprint |
|---|---|---|---|
| Deterministic results | 🟡 | ⭐ EvidenceBadge + paths | NE-1, NE-7 |
| Data-flow / taint | 🟡 | ✅ CC-AUTH, CC-API, CC-INJ | NE-2, NE-3 |
| Quality gates | ✅ | ⭐ + CC-DELTA | NE-3, NE-8 |
| Architecture conformance | ✅ | ⭐ drift + graph | Shipped + NE-5 |
| Agentic analysis | 🟡 | ⭐ CC-AI-* | NE-4 |
| Compliance reporting | 🟡 | ✅ GATE export | NE-7, NE-8 |
| Portfolio aggregation | ⭐ | ⭐ fleet P6 | Shipped |
| SCA / SBOM / secrets | 🟡 | ✅ unified | NE-6, compose |
| Multi-SCM / CI agnostic | 🟡 | ✅ | Platform |
| Self-managed / air-gap | 🟡 | ✅ enterprise | Shipped path |

### Non-goals (unchanged — competitive honesty)

These Sonar rows are **not** native-launch targets — compose or post-launch Gen tracks:

- Native symbolic engine for 40 languages (use CodeQL/Semgrep compose — ADR-011)
- Claiming lower FP than Sonar without GATE-NE1 panel evidence
- Replacing Veracode-style binary audit workflows (source-first is our wedge)

### NE-8 competitive certification (added to launch)

| Gate | Evidence artifact |
|---|---|
| Sonar-row coverage | Each matrix row → ≥1 test or compose pack reference |
| GATE-NE1 | `GATE_NE1_CERTIFICATION.md` |
| Competitive audit | `native_engine/evidence/ne-8-competitive-audit.json` |
| Sales matrix | `SCANNER_COMPARISON_v2.md` (NE-8) |
| **Master competitive matrix** | `docs/vision/MASTER_VENRUK_COMPETITIVE_MATRIX.md` (Sets A–D) |
| **AI review parity docs** | `AI_REVIEW_PARITY_VS_CLAUDE_CODERABBIT.md`, `VERIFIED_FIX_GATE.md`, `GREPTILE_ARCHITECTURE_PARITY.md` |

---

## Appendix B — AI review & codebase intelligence competitors

**Full matrix:** [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md)  
**Master doc shell:** [MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md](../../vision/MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md)

CodeRabbit, Qodo Merge, Claude Review, Gitar, and Greptile compete in the **PR AI review lane**, not as full Engineering Intelligence Platforms. Venruk is **ahead on platform, fleet, correlation, reachability, and governance**; **honest gaps** on PR velocity, diagram UX, and conversational learning until NE-4…NE-8 augmentations and post-NE Gen/Face tracks.

### Extended goals (AI review lane)

| ID | Goal | Success measure | vs AI review bots |
|---|---|---|---|
| G13 | **Deterministic > probabilistic-only review** | CC-AI-* + scan_bridge; evidence on every critical | Claude, CodeRabbit |
| G14 | **Verified fix supremacy** | Fixes pass quality + security gates before merge | Gitar unverified autofix |
| G15 | **Architecture intelligence parity** | Graph export + drift; diagram hook NE-5 | Greptile visuals |
| G16 | **Master matrix at launch** | MASTER_VENRUK_COMPETITIVE_MATRIX MX-G1…G7 | All competitors Sets A–D |

### Competitor → sprint map (append)

| Competitor strength | Venruk answer | Sprint |
|---|---|---|
| CodeRabbit logic + loops | CC-LOGIC + CC-AI + Gen-5 memory track | NE-4, NE-5, post-NE |
| Qodo test gaps | NE-8 coverage compose pack | NE-8 |
| Claude 9 agents | scan_bridge + CC-AI (deterministic) | NE-4 |
| Gitar CI autofix | VERIFIED_FIX_GATE | NE-8 |
| Greptile diagrams | architecture_diagram_export | NE-5 |

