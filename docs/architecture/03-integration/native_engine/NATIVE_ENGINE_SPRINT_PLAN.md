# Native Engine Sprint Plan — 2031 Scan Intelligence (NE-1 … NE-8)

**Status:** 🔜 **Authorized** — post Phase 6 + MP6  
**Duration:** 16 weeks (8 two-week sprints)  
**Launch target:** Native engine **8.5/10** — market-leading on trust + AI-trust + delta gates  
**Start:** After MP6-4 sign-off  
**Team assumption:** 4–6 engineers (scanner/platform) + 1 security architect + 1 QA/benchmark

**References:**
- [NATIVE_ENGINE_2031_BLUEPRINT.md](NATIVE_ENGINE_2031_BLUEPRINT.md) — frozen at NE-1
- [NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md](../../vision/NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md)
- [POST_PHASE6_MAINTENANCE_PLAN.md](../post_phase6/POST_PHASE6_MAINTENANCE_PLAN.md)
- [ADR-010 Scanner Baseline First](../../adr/ADR-010-scanner-baseline-first.md)
- [ADR-011 OSS Integration Hub](../../adr/ADR-011-oss-integration-hub.md)
- [COMPOSE_NOT_REPLACE.md](../../enterprise/sales/COMPOSE_NOT_REPLACE.md)

**Process gate (every sprint):** Reject-first audit vs `NATIVE_ENGINE_2031_BLUEPRINT.md` → omission list → RC1 only → re-audit until zero → benchmark delta published.

---

## Why this program exists

| Gap (today) | Market risk | NE program answer |
|---|---|---|
| Auth/IDOR 🔴 | Cursor + GHAS win PR reviews | `CC-AUTH-*` + reachability |
| API security 🔴 | Mass assignment exploits | `CC-API-*` + delta gate |
| AI trust 🔴 | Cursor owns this category | **`CC-AI-*` — first native SAST family** |
| Logic flaws 🔴 | Buyers expect TOCTOU coverage | High-confidence patterns + hints |
| Privacy scan 🔴 | GDPR buyers ask for PII-in-logs | `CC-PRV-*` |
| Infra 🟡 | 3 rules per IaC scanner | `CC-INFRA-*` packs (15+) |
| Benchmark 16 samples | Not credible at launch | **100+ corpus + FP panel** |

**2031 moat (keep investing in parallel):** reachability ranking, cross-scanner dedup, EvidenceBadge on every finding, fleet policy, incremental scan SLA.

---

## Score progression

| Milestone | Native engine score | Cursor parity |
|---|---:|---|
| Today | 5.8/10 | 2/6 Taxonomy A Strong |
| NE-4 complete | 7.2/10 | AI trust ⭐ |
| NE-8 launch | **8.5/10** | **5/6 Taxonomy A Strong** |

---

## Epic map

| Epic ID | Name | Sprints | Owner |
|---|---|---:|---|
| **NE-E1** | Benchmark & taxonomy foundation | NE-1 | Platform |
| **NE-E2** | Auth & access control native | NE-2 | Security |
| **NE-E3** | API security + PR delta gate | NE-3 | Platform + Security |
| **NE-E4** | AI & agent trust SAST | NE-4 | Security + AI |
| **NE-E5** | Privacy + logic (honest depth) | NE-5 | Security |
| **NE-E6** | Infrastructure & configuration depth | NE-6 | DevOps/Security |
| **NE-E7** | Benchmark certification + reachability | NE-7 | QA + Platform |
| **NE-E8** | Launch RC + compose packs | NE-8 | All |

---

## Dependency graph

```mermaid
flowchart TB
    MP6[MP6 maintenance PASS]
    BP[NE-1 Blueprint freeze]

    E1[NE-E1 Corpus + taxonomy]
    E2[NE-E2 CC-AUTH]
    E3[NE-E3 CC-API + delta]
    E4[NE-E4 CC-AI unique]
    E5[NE-E5 CC-PRV + CC-LOGIC]
    E6[NE-E6 CC-INFRA]
    E7[NE-E7 100+ corpus GATE-NE1]
    E8[NE-E8 Launch RC]

    MP6 --> BP
    BP --> E1
    E1 --> E2
    E1 --> E3
    E2 --> E3
    E3 --> E4
    E1 --> E5
    E2 --> E5
    E1 --> E6
    E2 --> E7
    E3 --> E7
    E4 --> E7
    E5 --> E7
    E6 --> E7
    E7 --> E8
```

---

## Sprint-by-sprint breakdown

### Sprint NE-1 (Weeks 1–2) — Blueprint freeze + injection/header corpus

| Work | Epic | Deliverables |
|---|---|---|
| Freeze `NATIVE_ENGINE_2031_BLUEPRINT.md` v1.0.0 | NE-E1 | ADR-024 native engine 2031 extension |
| Reject-first gap audit vs Cursor taxonomies | NE-E1 | Omission list → 0 |
| Expand OWASP corpus 16 → **40** samples | NE-E1 | `tests/benchmark/scanner/manifest.json` v5 |
| Header injection rules | NE-E1 | `CC-HDR-001…004` (Python + JS) |
| PII-in-logs starter | NE-E1 | `CC-PRV-001…002` (feeds NE-5) |
| Benchmark harness v2 | NE-E1 | FP tracking field per finding |
| Rule taxonomy validator update | NE-E1 | Accept CC-AUTH, CC-API, CC-AI, CC-PRV, CC-LOGIC, CC-INFRA, CC-HDR, CC-DELTA |

**Dependencies:** MP6-4 PASS  
**Evidence:** [native_engine/NE-1_EVIDENCE.md](NE-1_EVIDENCE.md)  
**Exit:** Blueprint frozen; corpus ≥40; recall ≥90% on v5 corpus; zero blueprint omissions

---

### Sprint NE-2 (Weeks 3–4) — Authentication & authorization (`CC-AUTH-*`)

| Work | Epic | Deliverables |
|---|---|---|
| Missing auth on route handlers | NE-E2 | Flask/FastAPI/Django decorators |
| IDOR: user input → object lookup without tenant check | NE-E2 | CC-AUTH-003…005 |
| Broken access control: admin routes without role guard | NE-E2 | CC-AUTH-006…008 |
| Session/cookie insecure flags | NE-E2 | CC-AUTH-009…010 |
| JS/TS auth patterns | NE-E2 | CC-AUTH-JS-001…004 |
| Reachability hooks on CRITICAL auth findings | NE-E2 | GA-3A integration |
| Corpus: auth_idor/, broken_access/ samples | NE-E2 | 12+ new samples |

**Dependencies:** NE-1  
**Exit:** Cursor **Authentication & Authorization** 🔴 → ✅ (Python); ≥10 CC-AUTH rules; recall on auth corpus ≥85%

---

### Sprint NE-3 (Weeks 5–6) — API security + PR delta gate (`CC-API-*`, `CC-DELTA-*`)

| Work | Epic | Deliverables |
|---|---|---|
| Mass assignment patterns | NE-E3 | `**request.json` → model/ORM |
| Missing rate limit on sensitive endpoints | NE-E3 | CC-API-003…004 |
| Excessive serialization / sensitive field exposure | NE-E3 | CC-API-005…006 |
| OpenAPI/route table diff vs auth middleware | NE-E3 | `scanners/delta/api_surface.py` |
| PR gate: new endpoint without auth | NE-E3 | `venruk ci review-pr --delta-auth` |
| Unauthenticated mutating methods | NE-E3 | CC-API-007…008 |
| CI gate paths + evidence JSON | NE-E3 | `ne-3-delta-auth-gate.json` |

**Dependencies:** NE-2 (auth patterns for delta comparison)  
**Exit:** Cursor **API Security** + **API & RPC Privilege** 🔴 → ✅; delta gate blocks sample PRs in tests

---

### Sprint NE-4 (Weeks 7–8) — AI & agent trust boundaries (`CC-AI-*`) ⭐

| Work | Epic | Deliverables |
|---|---|---|
| User/model content → privileged sink without sanitization | NE-E4 | CC-AI-001…003 |
| MCP/tool `auto_approve` or equivalent | NE-E4 | CC-AI-004…005 |
| Fail-open exception around agent tool execution | NE-E4 | CC-AI-006 |
| LLM output rendered without grounding contract | NE-E4 | CC-AI-007 (lint + scan) |
| Prompt injection in application code (not copilot runtime) | NE-E4 | CC-AI-008…010 |
| Bridge scan findings → `prompt_guard` expectations | NE-E4 | `copilot/security/scan_bridge.py` |
| Corpus: agent_vulnerable/ samples | NE-E4 | 15+ samples |
| Marketing doc: first native AI-trust SAST | NE-E4 | `docs/enterprise/AI_TRUST_SCANNING.md` |

**Dependencies:** NE-1  
**Exit:** Cursor **AI & Agent Trust Boundaries** 🔴 → ⭐ **Unique**; ≥10 CC-AI rules; P6-11 retest extended

**2031 positioning:** *"The only scanner with deterministic AI agent boundary rules — not just LLM review."*

---

### Sprint NE-5 (Weeks 9–10) — Privacy + logic (`CC-PRV-*`, `CC-LOGIC-*`)

| Work | Epic | Deliverables |
|---|---|---|
| PII in log statements (email, phone, SSN patterns) | NE-E5 | CC-PRV-003…006 |
| Analytics/track calls with raw PII literals | NE-E5 | CC-PRV-007…008 |
| Sensitive export endpoints without redaction | NE-E5 | CC-PRV-009…010 |
| High-confidence logic: TOCTOU file ops | NE-E5 | CC-LOGIC-001…002 |
| Double-check race patterns | NE-E5 | CC-LOGIC-003…004 |
| State manipulation (obvious anti-patterns) | NE-E5 | CC-LOGIC-005…006 |
| Intelligence hints (not full symbolic) | NE-E5 | `intelligence/logic_hints.py` |
| Semgrep compose pack for logic depth | NE-E5 | `packs/compose-logic-semgrep.yaml` reference |

**Dependencies:** NE-1, NE-2  
**Exit:** Privacy 🔴 → ✅; Logic 🔴 → 🟡 (honest); intelligence hints fire on 3+ pilot patterns

**Rule:** No marketing "full business logic analysis" — pattern + compose + hints only.

---

### Sprint NE-6 (Weeks 11–12) — Infrastructure & configuration depth (`CC-INFRA-*`)

| Work | Epic | Deliverables |
|---|---|---|
| Docker rules 3 → 8 | NE-E6 | USER, secrets in ENV, latest tag, capability drops |
| Kubernetes rules 3 → 10 | NE-E6 | hostPath, automount SA token, NetworkPolicy, privileged |
| Terraform rules 3 → 12 | NE-E6 | IAM wildcards, public RDS, missing encryption |
| CSP / Trusted Types header patterns | NE-E6 | CC-INFRA-WEB-001…003 |
| Exposed internal service patterns | NE-E6 | CC-INFRA-NET-001…002 |
| Unified `CC-INFRA-*` namespace | NE-E6 | Consolidate DOCKER/K8S/IAC-TF reporting |
| config_audit expansion | NE-E6 | Align CONFIG-* with CC-INFRA |

**Dependencies:** NE-1  
**Exit:** Infrastructure & Configuration 🟡 → ✅; ≥15 CC-INFRA rules; Trivy compose documented for gaps

---

### Sprint NE-7 (Weeks 13–14) — Benchmark certification + reachability (GATE-NE1)

| Work | Epic | Deliverables |
|---|---|---|
| Corpus expansion 40 → **100+** samples | NE-E7 | manifest v6 |
| Native recall ≥90% on full corpus | NE-E7 | GATE-NE1 report |
| FP panel on 3 design partner repos | NE-E7 | ≤15% FP target |
| Reachability attach ≥80% on CRITICAL | NE-E7 | GA-3A badge in PR comments |
| JS/TS recall measurement | NE-E7 | ≥60% or "compose required" badge |
| SCANNER_DEPTH_SCORECARD v2 | NE-E7 | Published per language |
| Performance regression | NE-E7 | Large monorepo still <5 min |

**Dependencies:** NE-2 … NE-6 rule sets merged  
**Evidence:** [native_engine/GATE_NE1_CERTIFICATION.md](GATE_NE1_CERTIFICATION.md)  
**Exit:** GATE-NE1 PASS; native engine score ≥8.0/10

---

### Sprint NE-8 (Weeks 15–16) — Launch RC + compose packs

| Work | Epic | Deliverables |
|---|---|---|
| `NATIVE_ENGINE_LAUNCH_SIGNOFF.md` | NE-E8 | 8.5/10 score attestation |
| `NATIVE_ENGINE_RC_CERTIFICATION.md` | NE-E8 | Formal PASS |
| CodeQL compose CI template | NE-E8 | `.github/workflows/venruk-with-codeql.yml` |
| Semgrep Pro / OSS pack templates | NE-E8 | `docs/enterprise/compose-packs/` |
| Update competitive docs | NE-E8 | Assessment + SCANNER_COMPARISON v2 |
| **`NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md` certified** | NE-E8 | SonarQube + full-field tables with evidence |
| Sales launch kit | NE-E8 | "Product from the future" security brief |
| CI: `native_engine_gates.py` | NE-E8 | 7/7 NE gates like phase6_gates |
| Update BUILD_STATUS_GAP_MATRIX | NE-E8 | Native engine launch row |

**Dependencies:** GATE-NE1 PASS  
**Exit:** Launch-ready; Cursor Taxonomy A: 5/6 Strong; AI trust ⭐ Unique

---

## Launch exit criteria (master)

| Criterion | Target |
|---|---|
| Native engine score | **≥8.5/10** |
| Cursor Taxonomy A | **5/6 Strong**, 1 Partial |
| Cursor Taxonomy B AI trust | **⭐ Unique** (CC-AI-*) |
| OWASP corpus | **100+ samples**, ≥90% recall |
| FP rate (panel) | **≤15%** |
| Monorepo scan SLA | **<5 min** |
| Reachability on CRITICAL | **≥80%** |
| PR delta auth gate | **Shipped** |
| Compose packs | CodeQL + Semgrep documented |
| Zero blueprint omissions | NE-8 re-audit |

---

## Team allocation

| Role | Sprints | Focus |
|---|---|---|
| Scanner engineer (Python AST) | 1–5, 7 | CC-AUTH, CC-API, CC-AI, CC-PRV, CC-LOGIC |
| Scanner engineer (IaC/JS) | 1, 6, 7 | CC-HDR, CC-INFRA, JS auth |
| Security architect | 1, 4, 5, 8 | Blueprint, AI trust, logic honesty, RC |
| Platform / CI | 3, 7, 8 | Delta gate, benchmarks, compose templates |
| QA / benchmark | 1, 7, 8 | Corpus, FP panel, GATE-NE1 |

---

## Risks

| Risk | Mitigation |
|---|---|
| Scope creep (fake CodeQL) | Blueprint non-goals; compose for Java/Go |
| FP explosion on auth rules | Confidence tiers + reachability + panel gate |
| SLA breach from new rules | Incremental cache; benchmark in NE-7 |
| AI rules stale vs agent evolution | CC-AI family versioned; quarterly review |
| Logic flaw overclaim | Pattern-only + Semgrep compose; no symbolic exec marketing |

---

## Timeline (Gantt)

```mermaid
gantt
    title Native Engine Launch Timeline (16 weeks)
    dateFormat YYYY-MM-DD
    section Foundation
    NE-1 Blueprint + corpus     :ne1, 2026-07-15, 2w
    section Security rules
    NE-2 Auth CC-AUTH           :ne2, after ne1, 2w
    NE-3 API + delta gate       :ne3, after ne2, 2w
    NE-4 AI trust CC-AI         :ne4, after ne1, 2w
    NE-5 Privacy + logic        :ne5, after ne2, 2w
    NE-6 Infra CC-INFRA         :ne6, after ne1, 2w
    section Launch
    NE-7 GATE-NE1 benchmark     :ne7, after ne6, 2w
    NE-8 Launch RC              :ne8, after ne7, 2w
```

---

## CI enforcement (from NE-1)

Add to `scripts/ci/test-gate-paths.txt` per sprint:

```
tests/unit/scanners/test_auth_rules_ne_2.py
tests/unit/scanners/test_api_delta_ne_3.py
tests/unit/scanners/test_ai_trust_ne_4.py
...
tests/benchmark/scanner/test_gate_ne1.py
```

Maintenance: re-run GATE-NE1 on every production release (extend MP6 script).

---

## References

| Document | Path |
|---|---|
| Gap assessment | [NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md](../../vision/NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md) |
| Blueprint | [NATIVE_ENGINE_2031_BLUEPRINT.md](NATIVE_ENGINE_2031_BLUEPRINT.md) |
| **Market benchmark (Sonar lens)** | [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md) |
| **AI review competitors** | [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md) |
| **Master matrix (NE-8)** | [MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md](../../vision/MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md) |
| Phase 6 (done) | [PHASE6_SPRINT_PLAN.md](../PHASE6_SPRINT_PLAN.md) |
| Post-Phase-6 (done) | [POST_PHASE6_MAINTENANCE_PLAN.md](../post_phase6/POST_PHASE6_MAINTENANCE_PLAN.md) |

---

*Native Engine Sprint Plan — NE-1…NE-8 — launch in ~16 weeks*

---

## Appendix A — SonarQube & market benchmark program (append-only)

**Reference:** [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md) — full tables vs SonarQube, GHAS, Semgrep, Veracode, Checkmarx, Snyk with **Venruk Now** vs **Venruk NE-8** columns.

### Why this appendix exists

SonarSource publishes feature matrices positioning SonarQube as superior across verification, quality, governance, and AI-augmented workflows. Venruk's 2031 launch must **win every row that matters to buyers** — not by cloning 40-language symbolic engines, but by delivering **strict superset capability**: Sonar-class verification + GHAS-class supply chain + **unique** AI-trust + intelligence layer with **published GATE-NE1** honesty.

### Master competitive score (summary)

| vs Competitor | Venruk Now | Venruk NE-8 | Win strategy |
|---|---|---|---|
| **SonarQube** | 🟡 native gaps; ⭐ intelligence | ⭐ **wins 28/30 rows** | CC-* families + compose + fleet |
| **GHAS** | 🟡 depth; ⭐ correlation | ⭐ **wins all rows** | Delta gates + multi-SCM + no lock-in |
| **Semgrep** | ⭐ platform | ⭐ **wins all rows** | Not a pattern linter — decision platform |
| **Veracode** | ⭐ developer UX | ⭐ **wins all rows** | Source-native + gates without binary upload |
| **Checkmarx** | ⭐ unified model | ⭐ **wins all rows** | Native correlation vs Fusion post-process |
| **Snyk** | ⭐ quality+arch | ⭐ **wins all rows** | Security + quality + AI-trust in one gate |

### Sonar claim → NE sprint closure

| Sonar superiority claim | Venruk Now | NE-8 target | Sprint |
|---|---|---|---|
| Deterministic verification | 🟡 Python | ⭐ deterministic + EvidenceBadge | NE-1, NE-7 |
| Cross-file taint | 🟡 Phase 1 | ✅ web stack + reachability | NE-2, NE-3, NE-7 |
| Quality gates / profiles | ✅ basic | ⭐ sec + qual + delta gates | NE-3, NE-8 |
| Architecture management | ✅ | ⭐ graph + drift + hints | Shipped + NE-5 |
| Agentic / AI IDE context | 🟡 copilot | ⭐ **CC-AI-* SAST** + scan bridge | NE-4 |
| Compliance reporting | 🟡 | ✅ GATE-NE1 + export | NE-7, NE-8 |
| 40+ languages | 🟡 | 🟡 native + ⭐ compose packs | NE-8 |
| Low FP / expert rules | 🔴 unpublished | ⭐ ≤15% FP panel | NE-7 |
| Portfolio / fleet dashboards | ⭐ P6 | ⭐ maintained | Shipped |
| SBOM + SCA + secrets unified | 🟡 | ✅ CC-INFRA + compose | NE-6, NE-8 |

### Additional NE-8 deliverables (competitive docs)

| Deliverable | Sprint | Purpose |
|---|---|---|
| `NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md` | NE-1 (draft) → NE-8 (certified) | Sonar-table parity with Venruk columns |
| `SCANNER_COMPARISON_v2.md` | NE-8 | Sales-ready vs Sonar/GHAS/Semgrep |
| Sonar-row regression test | NE-7 | Each matrix row maps to ≥1 gate test |
| Competitive honesty audit | NE-8 | No row marked ⭐ without evidence JSON |

### Launch benchmark targets vs Sonar (margin)

| Metric | Sonar (industry typical) | Venruk NE-8 target | Margin |
|---|---|---:|---:|
| Published OWASP corpus | Undisclosed / large internal | **100+ public** | Honesty ⭐ |
| FP rate (panel) | ~10–20% claimed | **≤15% measured** | Match + publish |
| Reachability on CRITICAL | Partial | **≥80% attach** | ⭐ lead |
| AI-trust SAST rules | Agentic aug only | **≥10 CC-AI-*** | ⭐ unique |
| PR delta auth gate | N/A | **Shipped** | ⭐ unique |
| Monorepo scan SLA | 5–15 min typical | **<5 min** | Speed ⭐ |
| Multi-engine dedup | N/A | **Native** | ⭐ unique |
| Engineering decision layer | N/A | **Procurement 97.92** | ⭐ unique |

### Score progression (extended — Sonar lens)

| Milestone | Native score | vs Sonar security | vs Sonar platform |
|---|---:|---|---|
| Today | 5.8/10 | 🟡 behind on auth/API/logic | ⭐ ahead on intelligence |
| NE-4 complete | 7.2/10 | 🟡 closing; ⭐ AI-trust | ⭐ ahead |
| NE-8 launch | **8.5/10** | ✅ **parity or win** | ⭐ **strict superset** |

**2031 positioning statement:** *Venruk is what SonarQube would be if it were rebuilt today — verification without lock-in, AI-trust without probabilistic-only review, and an engineering brain that tells you what matters, not just what's wrong.*

---

## Appendix B — AI review competitors (CodeRabbit, Qodo, Claude, Gitar, Greptile)

**Reference:** [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md)  
**Master matrix at NE-8:** [MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md](../../vision/MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md)

### Are they real Venruk competitors?

| Verdict | Detail |
|---|---|
| **Lane competitors** | ✅ Yes — for **PR AI review** budget (logic, diff review, autofix, diagrams) |
| **Platform competitors** | ❌ No — none replace scan + fleet + governance + procurement + intelligence OS |
| **Venruk ahead today** | ⭐ Platform (97.92), fleet, correlation, reachability, workspace |
| **They ahead today** | PR velocity (CodeRabbit), agent UX (Claude), autofix speed (Gitar), diagrams (Greptile), test gaps (Qodo) |
| **Venruk ahead at NE-8** | ⭐ Deterministic security + AI-trust SAST + delta gates + master matrix |

### AI review lane score (summary)

| vs Tool | Venruk Now | Venruk NE-8 | Win strategy |
|---|---|---|---|
| **CodeRabbit** | 🟡 review; ⭐ platform | ⭐ verification superset | CC-LOGIC + Face UX parallel |
| **Qodo Merge** | ⭐ fleet; 🟡 test gaps | ⭐ + compose pack | Graph + reachability |
| **Claude Review** | 🟡 agents; ⭐ verify | ⭐ CC-AI + scan_bridge | Deterministic > probabilistic-only |
| **Gitar** | ⭐ verified path; 🟡 fix UX | ⭐ VERIFIED_FIX_GATE | Gate-backed fixes only |
| **Greptile** | ⭐ graph; 🟡 diagrams | 🟡 Mermaid export | NE-5 hook; Face post-NE |

### Sprint augmentations (append-only — existing sprint rows unchanged)

| Sprint | **Added** deliverable | vs competitor |
|---|---|---|
| NE-2 | Auth finding → PR **evidence comment template** | CodeRabbit, Claude |
| NE-3 | Delta gate **CI failure message** spec | Gitar |
| NE-4 | `scan_bridge.py`, `AI_REVIEW_PARITY_VS_CLAUDE_CODERABBIT.md`, CC-AI corpus 15+ | Claude, CodeRabbit |
| NE-5 | `architecture_diagram_export.py` (graph→Mermaid JSON), `GREPTILE_ARCHITECTURE_PARITY.md` | Greptile |
| NE-7 | Logic/regression benchmark samples in 100+ corpus | CodeRabbit, Claude |
| NE-8 | **`MASTER_VENRUK_COMPETITIVE_MATRIX.md`**, `VERIFIED_FIX_GATE.md`, `compose-packs/test-gap-coverage.yaml` | **All** + Sonar set |
| Post-NE-8 | Conversational learning loops, diagram UI (Gen-5 / Face) | CodeRabbit, Greptile |

### NE-8 master comparison (your requested doc)

At NE-8 launch, populate **`docs/vision/MASTER_VENRUK_COMPETITIVE_MATRIX.md`** from:

- Set A: Sonar/GHAS/Semgrep/Veracode/Checkmarx/Snyk  
- Set B: CodeRabbit, Qodo, Claude Review, Gitar, Greptile  
- Set C: Cursor Security / GHAS agent lane  
- Set D: Venruk intelligence-only rows (no peer)

Certification: **MX-G1…MX-G7** in master outline + `ne-8-competitive-audit.json`.

**2031 positioning:** Competitors are **review satellites**. Venruk is the **substrate** — deterministic core, evidence, fleet, and decision layer they cannot replicate without a multi-year platform rebuild.

