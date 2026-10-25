# Phase 5 Competitive Benchmark Matrix

**Blueprint:** [PHASE5_ARCH_BLUEPRINT.md](PHASE5_ARCH_BLUEPRINT.md)  
**Reference:** [PRODUCT_TIER_AND_ACCESS_MODEL.md](../../04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md) §15.2

---

## P5-E1 — Static analysis + SBOM

| Competitor | Current parity | Remaining gaps | Phase 5 target | Future (P6+) |
|---|---|---|---|---|
| **SonarQube** | ⚠️ 40% — core SAST, quality | Language breadth, quality gates UI | 80% rule coverage; CI gate | Quality gate UI parity |
| **Semgrep** | ⚠️ 35% — taint rules | Custom rule packs, supply chain rules | Rule pack v2 OWASP/CWE | Custom rule SDK |
| **Snyk** | ⚠️ 50% — dependencies scanner | SBOM export, license policy, container | SPDX/CycloneDX + policy | Live Snyk ingest optional |
| **FOSSA** | ❌ 20% | SBOM depth, license reports | Export parity Team+ | Legal report templates |
| **Chainguard** | ❌ 10% | Image signing correlation | Digest → scan link stub | Full attestation chain |

---

## P5-E2 — Architecture intel + search

| Competitor | Current parity | Gaps | P5 target | Future |
|---|---|---|---|---|
| **CAST** | ⚠️ 30% — Gen1 evolution | Enterprise UI trends | Dashboard debt trends | CAST import |
| **CodeScene** | ⚠️ 25% — hotspots in Gen1 | Evolution charts | Hotspot evolution panel | CodeScene API |
| **Sourcegraph** | ❌ 15% | Symbol search UX | Connector v1 | Deep integration |

---

## P5-E3 — AI review + analytics

| Competitor | Current parity | Gaps | P5 target | Future |
|---|---|---|---|---|
| **CodeRabbit** | ⚠️ 45% — Gen4 PR review CLI | App-native comments, zero CLI | GitHub App comments | Team templates |
| **Greptile** | ⚠️ 30% | Evidence grounding | PlatformResult citations | — |
| **Graphite** | ❌ 20% | PR workflow | Check + comment | Stacked PRs N/A |
| **LinearB** | ❌ 25% — Gen3 outcomes | DORA export | JSON/CSV DORA | LinearB API sync |
| **DX** | ❌ 20% | Developer experience metrics | DORA subset | DX platform API |

---

## P5-E4 — Runtime bridge

| Competitor | Current parity | Gaps | P5 target | Future |
|---|---|---|---|---|
| **Datadog** | ❌ 10% — stub | Incident correlation | Webhook + correlate demo | Bi-directional |
| **Sentry** | ❌ 10% | Stack → finding | Webhook receiver | Release tracking |
| **New Relic** | ❌ 5% | — | Deferred connector | Phase 6 |

**Principle:** Integrate — never rebuild APM.

---

## P5-E5 — GitHub/GitLab App

| Competitor | Current parity | Gaps | P5 target | Future |
|---|---|---|---|---|
| **GitHub Advanced Security** | ⚠️ 35% | Native Checks, code scanning UX | Venruk Check Run + gate | GHAS coexistence doc |
| **GitLab Security** | ❌ 20% | MR gates | GitLab stub | Full parity |

---

## P5-E6 — Dashboard

| Competitor | Current parity | Gaps | P5 target | Future |
|---|---|---|---|---|
| **Venruk dashboard v1** | ⚠️ 55% — store sync | Copilot chat, trends, policy admin | Dashboard v2 store-only | Exec mobile |
| **Backstage** | ❌ 15% | Plugin | API stability only | Backstage plugin P6 |

---

## P5-E7 — IDE

| Competitor | Current parity | Gaps | P5 target | Future |
|---|---|---|---|---|
| **VS Code** | ⚠️ 30% — MCP exists | Inline diagnostics | MCP + v0.1 extension | Marketplace GA |
| **JetBrains** | ❌ 10% | Plugin | API parity doc | Plugin v0.1 |
| **Cursor** | ⚠️ 40% — MCP works | Reachability inline | MCP tools expanded | Native partnership N/A |

---

## Cross-cutting — Venruk compound advantage

| Dimension | Specialists | Venruk Phase 5 |
|---|---|---|
| Attack path reachability | Rare | ✅ Gen1 frozen |
| Org fleet intelligence | Fragmented | ✅ Gen2 |
| Learning + outcomes | Separate tools | ✅ Gen3 |
| Evidence copilot | LLM-only competitors | ✅ Gen4 |
| End-to-end loop | None combined | 🎯 Phase 5 target |

**Procurement narrative:** Phase 5 closes **tool-count** gaps; Venruk retains **compound intelligence** moat no specialist matches.
