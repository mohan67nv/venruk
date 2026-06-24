# Venruk product assessment — July 2026

**Date:** 2026-07-01  
**Context:** Post MRP-10 / Wave C midpoint; self-scan grade **B (81/100)**

---

## Executive summary

Venruk is building an **engineering intelligence platform** — unified scan → graph → reachability → policy → fleet → dashboard → copilot — not a point scanner. That positioning is ahead of where most single-purpose tools stop, but behind giants on distribution, domain depth, and managed SaaS.

**Composite vs giants today:** ~**6.5/10** for mid-market buyers wanting one platform; ~**5/10** for Fortune 500 procurement until SaaS, SSO, pen test, and published benchmarks are live.

Wave C (MRP-07 → MRP-10) moved Venruk from strong prototype toward **enterprise-credible** infrastructure. MRP-11–12 remain required for fleet scale, API rate limits, full SSO, and GATE-C1.

---

## Self-scan mirror (dogfooding)

| Dimension | Score | Grade | Notes |
|---|---:|---|---|
| Security | 86 | A | Core scanners + policy solid |
| Quality | 100 | A+ | |
| Maintainability | 100 | A+ | |
| Architecture | 0 | F | Real chokepoints flagged (runtime, fabric, dashboard script) — product working as designed |
| Compliance | 100 | A+ | |
| **Overall CTO** | **81** | **B** | |

Reachability strict-mode CI failure was a **config gap** (GA-3A caps), fixed via `.venruk.yml` `reachability` section — not a fundamental engine failure.

---

## Rating vs giants (category-by-category)

| Category | Venruk | SonarQube | CodeQL | Snyk | GitHub Advanced Security |
|---|---:|---:|---:|---:|---:|
| Unified workspace + CTO score | **8** | 6 | 5 | 5 | 6 |
| SAST depth (single language) | 6 | **9** | **9** | 6 | 8 |
| Secrets | 7 | 6 | 5 | 7 | 7 |
| Dependency / supply chain | 5 | 6 | 5 | **9** | 8 |
| Reachability / attack paths | **7** | 4 | 8 | 7 | 7 |
| Architecture / tech-debt intel | **8** | 5 | 3 | 3 | 4 |
| Fleet / multi-repo orchestration | **7** | 6 | 5 | 7 | 6 |
| IDE distribution (VS Code + JetBrains) | 5 | **9** | 8 | 8 | 7 |
| Managed SaaS / SSO | 4 | **9** | 8 | **9** | **9** |
| GTM / brand / published benchmarks | 4 | **9** | **9** | **9** | 8 |
| AI copilot tied to scan context | **8** | 5 | 4 | 6 | 5 |

**Where Venruk wins:** composition + graph + policy + fleet + honest “compose don’t replace” positioning.  
**Where giants win:** depth in one lane, IDE ubiquity, dependency database, and “give me a URL.”

---

## What needs improvement (priority)

1. **Self-architecture debt** — Reduce chokepoints in `workspace/runtime.py`, `fabric/*`, `scripts/venruk_dashboard.py`.
2. **Reachability UX** — Surface when GA-3A caps hit so buyers understand `analysis_complete=false`.
3. **Dependency intel** — OSV + enricher is not Snyk-class; one-click Trivy/CodeQL compose in CI templates.
4. **Managed SaaS** — IF IS10 started; production needs Postgres tenants, JWKS OIDC, staging (MRP-11/12).
5. **JetBrains + MCP** — ES9 beta is findings-only; backend-heavy enterprises need IntelliJ parity.
6. **Fleet at scale** — MRP-11 live 100-repo; MRP-12 1000-repo qualification.
7. **Published benchmarks** — ES8 docs exist; need reproducible CI artifacts.
8. **Dependency CVEs** — e.g. gitpython GHSA; upgrade or document exception.

---

## Highest-value additions

| Addition | Why |
|---|---|
| Intelligence URL (SaaS POC) | Removes #1 enterprise blocker |
| One-click compose packs (CodeQL + Trivy + SARIF) | Honest parity without rebuilding giants |
| Fleet job dashboard + 100-repo live proof | Proves Organization+ tier |
| Reachability completeness badge in PR comments | Differentiator giants don’t surface |
| Architecture remediation playbooks | Turns Architecture F → actionable sprints |
| Design partner pilot kit | Converts qualification into revenue signal |
| JetBrains MCP wiring | Unlocks backend-heavy enterprises |

---

## Roadmap alignment

| Sprint | Focus |
|---|---|
| MRP-11 (current) | Fleet 100, API rate limits, SaaS+LLM gov, trust/pricing, IDE/MCP |
| MRP-12 | Fleet 1000, OIDC production, pen test scope, pilot launch |
| MRP-13–16 | Sign-off, GATE-D1/D2, master scorecard ≥85 |

**Bottom line:** Venruk is architecturally ambitious and technically real — a **credible challenger in unified intelligence**, not yet a replacement for Snyk/CodeQL/Sonar in their home lanes.
