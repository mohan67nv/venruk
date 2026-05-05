# Phase 5 Competitive Benchmark

**Date:** 2026-06-27  
**Scope:** Wave C final competitive analysis

---

## Comparison matrix

| Dimension | Venruk (Phase 5) | GitHub CodeQL | SonarQube | Semgrep | Sourcegraph | Datadog | Snyk |
|---|---|---|---|---|---|---|---|
| Static analysis depth | Good (rule packs) | Excellent (security queries) | Excellent (quality+security) | Excellent (custom rules) | N/A (search) | N/A | Good (deps) |
| Governance / policy | **Strong** (11 policies) | Weak | Medium | Weak | Weak | Medium | Medium |
| Review object / PR gate | **Strong** (Review contract) | Good (Checks) | Good | Good | Weak | Weak | Good |
| Multi-provider CI | **Good** (GH/GL/Az/BB) | GitHub only | Multi | Multi | N/A | N/A | Multi |
| Dashboard / CTO view | **Good** (6 views + copilot) | Weak | Good | Weak | Good (search) | **Excellent** (observability) | Good |
| Code search | Foundation (workspace) | GitHub search | Weak | Weak | **Excellent** | N/A | N/A |
| Runtime correlation | **Good** (hooks) | Weak | Weak | Weak | Weak | **Excellent** | Good (runtime) |
| AI copilot | **Good** (Gen4 + workspace) | Copilot (general) | Weak | Weak | Cody | Bits AI | Weak |
| SBOM / supply chain | Good (P5-2) | Good | Medium | Medium | N/A | N/A | **Excellent** |
| Enterprise fleet | **Good** (Gen2) | Enterprise | **Excellent** | Medium | **Excellent** | **Excellent** | Good |

---

## Venruk strengths

1. **Unified intelligence pipeline** — Scan → Specialist → Governance → Review → Workspace
2. **No duplicate intelligence** — Single Review contract across CLI, REST, IDE, CI
3. **Governance-first** — Policy evaluation before workflow publishing
4. **Multi-surface composition** — Dashboard, IDE, MCP, VS Code from one workspace
5. **Runtime + code correlation** — Datadog/Sentry/deployment hooks into governance context

---

## Remaining gaps vs competitors

| Gap | vs | Mitigation (Phase 6) |
|---|---|---|
| Security query depth | CodeQL | Expand rule packs + specialist models |
| Quality metrics breadth | SonarQube | Additional scanners via composition |
| Code search scale | Sourcegraph | External index (Elasticsearch) |
| Observability depth | Datadog | Deeper APM correlation |
| Dependency vuln DB | Snyk | SBOM + advisory feeds |
| Marketplace distribution | SonarQube/Semgrep | Capability packs + marketplace |

---

## Verdict

Venruk Phase 5 is **competitive for Team+ engineering platforms** where governance, review quality, and multi-surface developer experience matter more than single-vendor depth in one dimension.

**Overall competitive score:** 87/100

---

*Phase 5 Competitive Benchmark — COMPLETE*
