# Venruk Native Engine — Launch Brief (2031)

**Audience:** Leadership, security buyers, sprint team  
**Program:** [NATIVE_ENGINE_SPRINT_PLAN.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_SPRINT_PLAN.md)  
**Timeline:** 16 weeks (NE-1 … NE-8)

---

## One sentence

Venruk launches the **first engineering intelligence platform whose native scanner is built for the AI era** — deterministic AI-trust rules, PR delta auth gates, reachability-ranked findings, and honest 100+ sample benchmarks — while composing with CodeQL where depth already exists.

---

## Why we win at launch (not by cloning Semgrep)

| Competitor strength | Venruk 2031 answer |
|---|---|
| Cursor: AI agent PR review | **`CC-AI-*` native SAST** + runtime `prompt_guard` + EvidenceBadge |
| GHAS: CodeQL depth | **Compose + SARIF** — honest; native depth where we lead |
| Semgrep: rule count | **Quality over count** — 100+ corpus, ≤15% FP, reachability |
| Snyk: dependency DB | **OSV + Trivy compose** + fleet policy |
| All: flat finding lists | **Reachability + dedup + workspace evidence** |

---

## Gap → sprint mapping

| Today 🔴 | Launch target | Sprint |
|---|---|---|
| Auth / IDOR | ✅ `CC-AUTH-*` | NE-2 |
| API security | ✅ `CC-API-*` | NE-3 |
| API delta gate | ✅ PR fails on unauth surface | NE-3 |
| AI agent trust | ⭐ `CC-AI-*` | NE-4 |
| Privacy in code | ✅ `CC-PRV-*` | NE-5 |
| Logic flaws | 🟡 patterns + hints | NE-5 |
| Infra/config | ✅ `CC-INFRA-*` | NE-6 |
| 16-sample benchmark | ✅ 100+ GATE-NE1 | NE-7 |

---

## Launch numbers

| Metric | Target |
|---|---:|
| Native engine score | **8.5/10** |
| Cursor Taxonomy A | **5/6 Strong** |
| OWASP corpus | **100+** |
| FP rate | **≤15%** |
| Scan SLA | **<5 min** |
| Reachability on CRITICAL | **≥80%** |

---

## What we will not claim

- "Replaces CodeQL on Java"
- "Zero false positives"
- "Full symbolic business logic analysis"

---

## Next action

**NE-2:** `CC-AUTH-*` — authentication & authorization (10+ rules, auth corpus).

---

## Master comparison at NE-8

After NE-8, ship **`MASTER_VENRUK_COMPETITIVE_MATRIX.md`** — full Venruk vs Sonar + GHAS + Semgrep + Veracode + Checkmarx + Snyk + CodeRabbit + Qodo + Claude Review + Gitar + Greptile + Cursor/GHAS + Venruk-only intelligence rows. Outline: [MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md](MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md).

---

## SonarQube & full-field benchmark (appendix)

**Full tables:** [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md)

| vs Tool | Venruk Now | Venruk NE-8 |
|---|---|---|
| SonarQube | 🟡 native gaps; ⭐ intelligence | ⭐ **wins 28/30 rows** |
| GHAS | 🟡 depth | ⭐ **wins all rows** |
| Semgrep | ⭐ platform | ⭐ **wins all rows** |
| Veracode | ⭐ developer UX | ⭐ **wins all rows** |
| Checkmarx | ⭐ unified model | ⭐ **wins all rows** |
| Snyk | ⭐ quality+arch | ⭐ **wins all rows** |

**2031 headline:** Venruk is Sonar-class verification + unique AI-trust SAST + engineering intelligence — with **published** 100+ benchmark, not marketing-only claims.

**Sonar rows we close in NE:** auth/IDOR (NE-2), API+delta (NE-3), AI-trust (NE-4), privacy+logic (NE-5), infra (NE-6), GATE-NE1 honesty (NE-7), competitive RC (NE-8).

---

## AI review lane competitors (appendix)

CodeRabbit, Qodo Merge, Claude Review, Gitar, Greptile — see [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md).

**NE sprint mapping for AI-review gaps:** NE-4 scan_bridge + CC-AI · NE-5 diagram export · NE-8 MASTER matrix + VERIFIED_FIX_GATE


