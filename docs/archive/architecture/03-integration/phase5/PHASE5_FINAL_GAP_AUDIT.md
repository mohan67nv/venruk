# Phase 5 Final Gap Audit — Reject-First

**Date:** 2026-06-27 (revised — full plan reconciliation)  
**Scope:** Wave C closure **and** cross-check vs `PHASE5_SPRINT_PLAN.md` (P5-1…P5-13) + `GEN1_3_WIRING_SPRINT_PLAN.md`

---

## Scope reconciliation

Phase 5 was delivered in **three implementation waves**, not as a literal 13-sprint execution:

| Wave | Maps to (approx.) | Status |
|---|---|---|
| **Wave A** | P5-1…P5-5 (intelligence pipeline) | ✅ Frozen |
| **Wave B** | P5-6…P5-8 (workspace, dashboard, IDE framework) | ✅ Frozen |
| **Wave C** | Remaining enterprise product layer (workflow, search, runtime, VS Code scaffold) | ✅ Complete |

**Two valid completion definitions:**

| Definition | Verdict | RC1 |
|---|---|---|
| **Wave A + B + C mission** (re-scoped deliverables) | ✅ Complete | **0** |
| **Full original 13-sprint plan** (`PHASE5_SPRINT_PLAN.md`) | ⚠️ ~60–65% code items | **N/A** — see §Open vs full plan |

This document certifies **Wave C RC1 = 0** and honestly lists everything still open against the original 13-sprint plan.

---

## Round 1 — Wave C attempted rejections

| # | Area | Attempt | Resolution | Status |
|---:|---|---|---|---|
| 1 | GitHub App foundation | Missing webhook handler | `integrations/github_app/handler.py` | ✅ |
| 2 | GitHub Checks E2E | No check + comment path | `publish_review_e2e()` | ✅ |
| 3 | GitLab publishing | No live publisher | `publish/gitlab.py` | ✅ |
| 4 | Azure DevOps | No architecture | `publish/azure_devops.py` + renderer | ✅ |
| 5 | Bitbucket | No architecture | `publish/bitbucket.py` + renderer | ✅ |
| 6 | Publish registry | GitHub-only API | `WorkflowPublishRegistry` | ✅ |
| 7 | Code search | Missing | `venruk/search/` | ✅ |
| 8 | Copilot dashboard panel | Missing | `dashboard/copilot_panel.py` | ✅ |
| 9 | Runtime webhooks | Interface only | `integrations/runtime/` live hooks | ✅ |
| 10 | VS Code extension | Missing | `packages/venruk-vscode/` scaffold | ✅ |
| 11 | Large repo validation | Wave B only | Wave C performance + monorepo tests | ✅ |
| 12 | Competitive benchmark | Missing doc | `PHASE5_COMPETITIVE_BENCHMARK.md` | ✅ |
| 13 | Dashboard bypasses scanner | Risk | All widgets via EngineeringWorkspace | ✅ |
| 14 | Duplicate intelligence | Risk | Composition-only; Review single source | ✅ |

---

## Full 13-sprint plan cross-check

Reference: [PHASE5_SPRINT_PLAN.md](../PHASE5_SPRINT_PLAN.md)

| Sprint | Epic | vs full plan | Wave scope | Notes |
|---|---|---|---|---|
| **P5-1** | P5-E8, P5-E1 | ✅ DONE | Wave A | Blueprint, audits, RFC, SLA harness |
| **P5-2** | P5-E1 | ⚠️ PARTIAL | Wave A | SBOM + rule packs done; SBOM license engine + ZAP CI missing |
| **P5-3** | P5-E1, P5-E4 | ⚠️ PARTIAL | Wave A/C | Runtime webhooks done; container signing + deploy→scan correlation missing |
| **P5-4** | P5-E4, P5-E2, P5-E3 | ❌ OPEN | — | DORA export, debt/hotspot UI, k8s inventory feed |
| **P5-5** | P5-E2, P5-E3 | ⚠️ PARTIAL | Wave A/C | Check renderer + workspace search; no Sourcegraph/symbols, weak evidence audit |
| **P5-6** | P5-E5 | ⚠️ PARTIAL | Wave C | Handler + Check publisher; no App manifest/JWT install |
| **P5-7** | P5-E5, P5-E6 | ⚠️ PARTIAL | Wave B/C | Fleet done; install flow + policy admin missing |
| **P5-8** | P5-E6 | ⚠️ PARTIAL | Wave B/C | Copilot panel API; no chat UI, trends/compliance pages, exec mobile |
| **P5-9** | P5-E7 | ⚠️ PARTIAL | Wave B/C | MCP base + VS Code scaffold; no explain/impact/reachability tools or REST parity |
| **P5-10** | P5-E7, P5-E1, P5-E8 | ❌ OPEN | — | JetBrains, inline diagnostics, monorepo CI SLA gate, RFP matrix |
| **P5-11** | P5-E5, P5-E4 | ❌ OPEN | — | Pen test remediation, App rate limits, runtime pilot docs |
| **P5-12** | P5-E4, P5-E3, P5-E8 | ❌ OPEN | — | Golden-path demo, `docs/images/version5_phase5_parity/` |
| **P5-13** | P5-E8 | ⚠️ PARTIAL | Wave C | Final gap audit + certification docs; no `PHASE5_RC_CERTIFICATION_REPORT.md` or governance sign-off |

### Epic rollup (P5-E1…P5-E8)

| Epic | Full plan status | Delivered in waves |
|---|---|---|
| **P5-E1** Static + SBOM | PARTIAL | Rule packs, SBOM CLI ✅; license-on-SBOM, container signing ❌ |
| **P5-E2** Arch UI + search | PARTIAL | Workspace text search ✅; evolution UI, Sourcegraph ❌ |
| **P5-E3** AI review + DORA | PARTIAL | Review + Check renderer ✅; DORA export, full evidence audit ❌ |
| **P5-E4** Runtime bridge | PARTIAL | Webhook ingestion ✅; incident→finding loop, deploy→scan ❌ |
| **P5-E5** GitHub/GitLab App | PARTIAL | Publisher + handler ✅; JWT install, rate limits, enforced merge gate ❌ |
| **P5-E6** Full dashboard | PARTIAL | Fleet + 6 views + copilot panel API ✅; chat, policy admin, trends, mobile ❌ |
| **P5-E7** IDE extensions | PARTIAL | MCP + VS Code scaffold ✅; explain/impact/reachability, JetBrains ❌ |
| **P5-E8** RC certification | PARTIAL | Wave audits + final docs ✅; parity images, pen test, RFP update ❌ |

---

## Gen1–Gen3 wiring cross-check

Reference: [GEN1_3_WIRING_SPRINT_PLAN.md](../GEN1_3_WIRING_SPRINT_PLAN.md)

| Epic | Status | Notes |
|---|---|---|
| **W-E1** ScanService persist | ✅ DONE | `scan(persist=True)` single path; CI `review-pr` aligned 2026-06-27 |
| **W-E2** Dashboard store + fleet | ✅ DONE | Store-only sync; `/api/fleet` + FleetHealth UI |
| **W-E3** Fabric auto-inject | ✅ DONE | `resolve_fabric()` on Team+ copilot path |
| **W-E4** Outcomes webhooks | ⚠️ PARTIAL | `integrations/outcomes.py` + engine emit ✅; Jira outcome sync stub unwired |
| **W-E5** Gen3 cron | ✅ DONE | GitHub Action workflow + SaaS scheduler stub |
| **W-E6** Store read RBAC | ⚠️ PARTIAL | `bind_identity` ✅; cross-tenant case in `test_postgres_rls.py` only |

**Gen1–Gen3 wiring verdict:** ✅ **Safe to freeze.** Minor partials are test/coverage gaps, not architecture blockers.

---

## V1 — accepted deferrals (not RC1)

Items intentionally scoped out of Wave C; documented for Phase 6 or deployment wiring:

| # | Item | Bucket |
|---:|---|---|
| 1 | Live Azure DevOps / Bitbucket POST | Deployment wiring |
| 2 | GitHub App JWT install flow | Phase 6 hardening |
| 3 | VS Code marketplace publish | Phase 6 distribution |
| 4 | External search index (Elasticsearch/OpenSearch) | Phase 6 scale |
| 5 | Decision Records, Capability IDs, Marketplace | Phase 6 (explicit defer) |
| 6 | Pen test + remediation | Process / must-pause track |
| 7 | Exec mobile PWA | Optional Enterprise |

---

## Prioritized closure list — before Phase 6 kickoff

Recommended order. **P0** = close before calling Phase 5 “procurement-ready”; **P1** = high value, can run in parallel with Phase 6 start; **P2** = process / optional.

### P0 — Architecture gaps (composition-only, no frozen-gen changes)

| # | Item | Sprint ref | Effort | Why P0 |
|---:|---|---|---|---|
| 1 | **Runtime incident → finding correlation** | P5-3, P5-4, P5-E4 | 1 sprint | Closes Gen3 outcome loop; plan exit criterion |
| 2 | **Deploy webhook → scan snapshot mapping** | P5-3, P5-E4 | 0.5 sprint | Release SHA → store snapshot ID |
| 3 | **MCP tools: explain, impact, reachability** | P5-9, P5-E7 | 0.5 sprint | IDE mission incomplete without these |
| 4 | **REST `/explain`, `/impact` parity** | P5-9, P5-E7 | 0.5 sprint | IDE clients need non-MCP path |
| 5 | **Reconcile gap docs** | P5-E8 | Done | This document |

### P1 — Product surface depth (Team+ demo quality)

| # | Item | Sprint ref | Effort | Why P1 |
|---:|---|---|---|---|
| 6 | **DORA metrics export** (JSON/CSV from Gen3 outcomes) | P5-4, P5-E3 | 1 sprint | Layer 1 analytics parity |
| 7 | **Gen3 debt trends + hotspot chart** (dashboard widgets from EvolutionEngine) | P5-4, P5-E2 | 1 sprint | Architecture intel UI |
| 8 | **Dashboard trends + compliance pages** | P5-8, P5-E6 | 1 sprint | Sidebar links exist; routes missing |
| 9 | **GitHub App rate limit + retry** | P5-11, P5-E5 | 0.5 sprint | Production hardening |
| 10 | **Jira outcome sync wiring** (ADOPTED/IGNORED) | W-E4 | 0.5 sprint | Closes recommendation workflow 2B.7 |
| 11 | **Golden-path E2E test** (App + dashboard + IDE + runtime) | P5-12, P5-E8 | 0.5 sprint | Characterization suite |

### P2 — Process, optional, or Phase 6 natural home

| # | Item | Sprint ref | Notes |
|---:|---|---|---|
| 12 | Pen test vendor + remediation | P5-11 | Must-pause track |
| 13 | Sourcegraph connector (vs build index) | P5-5, P5-E2 | Plan default: integrate, don't rebuild |
| 14 | SBOM license policy engine | P5-2, P5-E1 | Evaluate SBOM components, not just recommendations |
| 15 | Container signing correlation | P5-3, P5-E1 | Digest → scan snapshot |
| 16 | Copilot chat UI in dashboard | P5-8, P5-E6 | Panel API exists; chat is UI work |
| 17 | Policy admin panel | P5-7, P5-E6 | Org+ profile |
| 18 | JetBrains plugin v0.1 | P5-10, P5-E7 | After VS Code UX validated |
| 19 | VS Code inline diagnostics | P5-10, P5-E7 | LSP-style hints |
| 20 | `docs/images/version5_phase5_parity/` | P5-12, P5-E8 | Diagram deliverable |
| 21 | RFP matrix update (Team+ 95%+) | P5-10, P5-E8 | PM/compliance |
| 22 | `PHASE5_RC_CERTIFICATION_REPORT.md` + governance sign-off | P5-13, P5-E8 | Formal RC naming |

**Suggested pre–Phase 6 sprint:** Complete **P0 items 1–4** (~2–3 weeks, composition-only). Defer P2 process items to Phase 6 or must-pause track.

---

## Freeze recommendation

| Layer | Freeze? | Condition |
|---|---|---|
| Generations 1–4 + Platform Integration | ✅ Yes | Already frozen |
| Gen1–Gen3 wiring (W-E1…W-E6) | ✅ Yes | RC1 PASS; minor test gaps only |
| Phase 5 Waves A, B, C (architecture) | ✅ Yes | Composition contract frozen |
| Phase 5 full 13-sprint plan | ⚠️ Partial | ~60–65%; P0 list above remains |
| Phase 6 start | ✅ Safe | After acknowledging P0/P1 backlog; no redesign required |

---

## RC1 summary

| Scope | RC1 |
|---|---:|
| **Wave C deliverables** | **0** |
| **Gen1–Gen3 wiring** | **0** (architecture) |
| **Full 13-sprint plan** | **22 open/partial items** — see §Prioritized closure list |

---

*Phase 5 Final Gap Audit — Wave C RC1 = 0; full plan reconciliation documented*
