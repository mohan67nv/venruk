# Venruk Enterprise Production Readiness Report

**Audience:** Executive sponsors, principal architects, engineering leadership  
**Perspective:** Cross-functional senior team (platform, backend, frontend, UX, cloud, security, SRE, product)  
**Date:** 2026-07-13  
**Repo state:** `venruk` 0.2.0 (PyPI Alpha), commit `8626537`, ~473 test modules, ~228 CI gate paths

---

## Executive verdict

Venruk is **not a prototype**. It is a **broad, working platform** with real scanning, intelligence store, CLI, API, dashboard, fleet, trust primitives, and extensive gate-test harness. Documentation and procurement signoffs describe **97.92/100 procurement completeness**; the code and operational reality describe something closer to **design-partner / private-cell POC readiness**.

| Launch posture | Verdict |
|----------------|---------|
| **Developer pilot / design partner** | **GO** — scan, dashboard, fleet, trust, private Helm deploy |
| **Organization+ SaaS (self-serve)** | **NO-GO** — billing, SSO depth, full CI truth, GA packaging |
| **Fortune 500 procurement (RFP-grade)** | **NO-GO** — SOC 2 Type II cert, F500 references, SAML, production ops proof |

**Principal architect recommendation:** Treat Venruk as **“enterprise-capable core, production-incomplete shell.”** Ship controlled pilots now; plan **2–3 hardening quarters** before GA.

---

## What you have today (strengths)

### Platform & scanning (Backend / Security engineering)
- **Native scanner engine (NE-1…NE-8)** with benchmark gates — secrets, SAST/taint, deps, architecture, IaC
- **Compose runners** — Semgrep, Trivy, Gitleaks, CodeQL workflow
- **Intelligence store** — filesystem + Postgres, tenant routing, RLS tests
- **CLI surface** — 30+ command groups (`scan`, `fleet`, `trust`, `copilot`, `watch`, `worker`, `compliance`, `mcp`, product programs)
- **Gate-test culture** — PQP, Phase 6, MRP, NE gates with evidence JSON

### API & integration (Backend / Platform)
- FastAPI: health, metrics, fleet, scans, policy, compliance, copilot, jobs
- **MCP server** for IDE/agent integration
- **GitHub App handler** (code exists; not a shipped marketplace product)
- **JWT auth** with production mode (`VENRUK_AUTH_MODE=production`)

### Presentation (Frontend / UX)
- **Next.js Face workspace** — 59 TSX files, 40+ widgets, VDS theme system
- **FastAPI BFF** — `/v1/api/*` for workspace, enterprise, product, execution, knowledge, learning
- **SARIF / HTML / PDF export** paths

### Enterprise foundations (Cloud / Security)
- **Helm chart** — API, dashboard, worker cells (`deploy/helm/venruk/`)
- **OIDC SSO pilot** — JWKS validation, 8/8 SSO checklist pass
- **RBAC scopes** at API boundary
- **Fleet** tested to 2,000 repos
- **Pen test cycle 2** documented; bug bounty live
- **SOC 2 observation program** — engineering remediation largely done; **certificate pending (2027-Q1 target)**

### Product programs (Product / Engineering)
- PC-01…PC-08 + DDE registered and wired (`src/venruk/product/registry.py`)
- OLP L6 / Gen10 readiness gates recently completed
- Complete product guide (`docs/VENRUK_COMPLETE_PRODUCT_GUIDE.md`)

---

## Capability truth (architecture registry)

From `src/venruk/platform/eng_capability_catalog.py` (116 ENG-* VPAS capabilities):

| Status | Count | Meaning |
|--------|------:|---------|
| **Implemented** | 12 | Core planes wired (compute, persistence, workspace, CLI, MCP, SARIF, projections) |
| **Partial** | 98 | Module exists; depth, scale, or enterprise hardening incomplete |
| **Missing** | 8 | Gen10 future evolution (ENG-0900…0907) — intentional |

**Product capabilities (PC-*):** All registered; most marked **`partial`** in `product/registry.py`.

**Interpretation:** The platform has **breadth with shallow enterprise depth** across intelligence, experience, OS, and enterprise layers.

---

## Production blockers (P0 — must close before GA)

### 1. CI / quality truthfulness
**Owner:** Platform Engineering, SRE  
**Gap:** PR CI runs **~228 gate paths**, not full **473 test modules**. Bulk unit/integration suites excluded per `docs/engineering/EXCLUDED_TESTS.md`.  
**Risk:** Regressions ship undetected; procurement diligence fails on “test coverage theater.”  
**Required:**
- Nightly `make check-full` on `main` with failure alerts
- Progressive expansion of `scripts/ci/test-gate-paths.txt` until full suite is green
- Release workflow blocks on full suite, not gate-only

### 2. Package & release maturity
**Owner:** Release Engineering  
**Gap:** PyPI classifier **Alpha** (`pyproject.toml`); manual `production-release.yml`.  
**Required:**
- Beta → Production classifier policy
- Semver + changelog + signed artifacts
- Air-gapped release bundle with verification script
- README/trust-center claims aligned with cert status

### 3. Identity & access (production SSO)
**Owner:** Security Engineering, Backend  
**Gap:** OIDC pilot signed off; **SAML not implemented**; HS256 dev JWT residual risk (`docs/enterprise/SSO_SECURITY_REVIEW.md`).  
**Required:**
- Production auth profile: RS256 only, no dev JWT leakage
- IdP key rotation automation (JWKS refresh on `kid` miss)
- Enterprise stance: OIDC-only **or** SAML for Okta/Azure AD buyers
- Dashboard login UX end-to-end (not CLI-dependent)

### 4. Billing & entitlements
**Owner:** Backend, Product, Finance systems  
**Gap:** Metering adapter-ready; Stripe deferred until `STRIPE_SECRET_KEY` (`docs/enterprise/BILLING_PRODUCTION_READINESS.md`).  
**Required:**
- Live PSP integration (Stripe or equivalent)
- Entitlement enforcement on fleet jobs, copilot, learning snapshots
- Admin billing UI + usage dashboards
- Invoice / contract tier mapping (Org+, Enterprise, air-gapped)

### 5. Compliance certificate (not code — calendar)
**Owner:** GRC, Legal, Security  
**Gap:** SOC 2 Type II in **observation**; target **2027-Q1** (`docs/enterprise/TRUST_CENTER.md`).  
**Required:**
- Complete observation period + auditor report
- Supplier review closure (`docs/compliance/SOC2_OBSERVATION_GAP_REMEDIATION.md`)
- Trust center updated with cert artifacts (not roadmap language)

### 6. Multi-tenant persistence at scale
**Owner:** Backend, DBA, Cloud  
**Gap:** Postgres index layer stubbed — `store/_postgres_indexes.py` raises `NotImplementedError`.  
**Required:**
- Implement finding/scan/workspace/deployment indexes for Postgres
- Load test cross-tenant isolation under fleet scale
- Backup/DR exercised in production-like environment (not just gate tests)

### 7. Domain-scoped policy engine
**Owner:** Governance / Platform  
**Gap:** Phase 2B.2 open in `BUILD_STATUS_GAP_MATRIX.md`.  
**Required:**
- Policy scoped by org / portfolio / repo / domain
- CI policy evaluation wired to enterprise buyer workflows
- Audit trail for policy decisions

---

## Enterprise gaps by workstream

### Security & compliance (CISO view)

| Capability | Status | Gap |
|------------|--------|-----|
| SOC 2 Type II | Observation | Certificate + auditor report |
| Pen test | Cycle 2 complete | Re-test after P0 auth/billing changes |
| GDPR export | SARIF/CycloneDX live | DPA, subprocessors, data map for EU |
| FedRAMP / ISO 27001 | Gap assessments only | Roadmap decision required |
| Audit to SIEM | JSONL filesystem | Splunk/Datadog/Sentinel native export |
| Secrets in prod | Helm + env | Vault/KMS integration, rotation runbooks |
| CI security gates | Trivy/Bandit non-blocking | Fail on Critical/High |

### Cloud & SRE (operations view)

| Capability | Status | Gap |
|------------|--------|-----|
| Helm/K8s deploy | Implemented | Production runbooks, on-call, escalation |
| Observability | `/metrics`, optional OTel | Default tracing backend, SLO dashboards, alerting |
| HA / DR | Tests exist (MRP-09/10) | Multi-AZ proof, RTO/RPO attestation |
| Worker queue scale | P6-4/P6-5 tested | Production queue backpressure, dead-letter ops |
| Private cell / air-gap | Documented | Signed offline bundle, no-phone-home verification |
| EU/US residency | `store/residency.py` partial | Region pinning in control plane + data plane |

### Backend / platform (staff engineers)

| Module | Status | What to build |
|--------|--------|---------------|
| Intelligence query engine | Stub | `find_similar`, dedup, graph queries (`intelligence/query/engine.py`) |
| Engineering memory (pgvector) | Deferred ADR-025 | Semantic recall across sessions/repos |
| Delivery intelligence | Proxy metrics | Real CI/CD telemetry (DORA) |
| Policy engine | Partial | Domain-scoped rules + explainability |
| Billing | Adapter | Live Stripe + entitlement middleware |
| Postgres indexes | Stub | Full index implementations |
| GitHub Checks App | Handler only | Marketplace app + Checks UI |
| Runtime bridge | Hooks | Live Datadog/Sentry/deploy correlation |

### Frontend / UX (design + engineering)

| Area | Status | What to build |
|------|--------|---------------|
| Face workspace | Rich shell | Org admin, SSO login, billing, fleet onboarding flows |
| Scan from UI | CLI-dependent | In-browser / API-triggered scan with progress |
| Enterprise admin | API-first | Tenant admin, RBAC management, audit viewer |
| Accessibility | Partial aria | WCAG 2.1 AA audit, keyboard nav, screen reader testing |
| Face agreement v1.3 | Draft | Sign-off or reconcile with existing `dashboard/web/` |
| Mobile / wallboard / Slack | Partial renderers | Production notification channels |
| Adaptive UI | 2031 deferral | Personalization engine depth (ENG-0304/0305) |

### Product & GTM (product management)

| Item | Status | Gap |
|------|--------|-----|
| Design partners | 3 active/LOI | F500 logos, reference case studies |
| Competitive matrix | Outline only | `MASTER_VENRUK_COMPETITIVE_MATRIX.md` missing |
| POC playbook | Documented | Repeatable 90-day pilot kit with outcome metrics |
| IDE marketplace | MCP bridge | VS Code / JetBrains published extensions |
| Pricing page | Doc only | Self-serve quote / tier comparison in product |
| Trust center | Preview | Live cert badges, subprocessors, status page |

### Developer experience (platform team)

| Item | Status | Gap |
|------|--------|-----|
| Tech debt | ~3,900+ Ruff issues | Burn-down to MRP-08 zero on gate paths |
| `make check` vs `make check-full` | Split | Single “release green” definition |
| Packaging | PyPI 0.2.0 | Stable channel, migration guides |
| PR learning dataset | Implemented | Expand auto-fix playbook coverage |
| Graphify | Regenerated | Keep in sync post-archive; not a blocker |

---

## Phase scorecard (from gap matrix)

| Phase | Deliverables done | Still open |
|-------|------------------:|------------|
| 0 Governance | ~80% | Full 2400+ test CI sign-off |
| 1 Wiring | ~95% | Progressive CLI disclosure |
| 2 Enterprise trust | ~78% | Domain-scoped policy |
| 3 Gen4 Copilot | ~92% ✅ frozen | GitHub Checks UI (Phase 5) |
| 4 Gen5 + SaaS | ~68% | **Production billing, live IdP JWKS** |
| 5 Experience | ~92% | GitHub App, IDE extensions, full dashboard |
| 6 Scale | ✅ signoff | **SOC 2 cert, F500 logos** (calendar/GTM) |

**Weighted engineering deliverables: ~88–92%**  
**Enterprise production readiness (honest): ~65–70%** when weighted by buyer-critical paths (identity, billing, cert, CI truth, UX completeness).

---

## Recommended implementation roadmap

### Quarter 1 — “Production integrity” (P0)

| # | Initiative | Teams | Exit criteria |
|---|------------|-------|---------------|
| 1 | Full CI truth | Platform, SRE | `make check-full` green on `main`; release blocked on failure |
| 2 | Auth hardening | Security, Backend | RS256-only prod; OIDC/SAML decision documented + implemented path |
| 3 | Live billing | Backend, Product | Stripe live; entitlements enforced on metered jobs |
| 4 | Postgres indexes + tenant pen-test | Backend, DBA | Indexes implemented; cross-tenant test report |
| 5 | Domain policy v1 | Governance, Backend | Org/repo-scoped policies in API + CI |
| 6 | Package GA signal | Release | Beta/Production classifier; trust claims aligned |

### Quarter 2 — “Enterprise parity” (P1)

| # | Initiative | Teams | Exit criteria |
|---|------------|-------|---------------|
| 7 | GitHub/GitLab App GA | Integrations | Marketplace listing + Checks in PR UI |
| 8 | Dashboard Org+ flows | Frontend, UX | SSO login, admin, billing, fleet UI complete |
| 9 | Observability pack | SRE, Cloud | Grafana/Datadog templates, SLO alerts, runbooks |
| 10 | pgvector memory | Intelligence | ADR-025 ENG-0004/0109 closed |
| 11 | SIEM audit export | Security | Audit stream to enterprise sink |
| 12 | Blocking security CI | Security | Critical/High vulns fail build |
| 13 | Air-gapped bundle | Release, Cloud | Signed offline install verified |

### Quarter 3+ — “Market leadership” (P2)

- IDE marketplace extensions (separate repos)
- Gen6–8 depth (cluster runtime, enterprise analytics, Slack/wallboard/mobile)
- Adaptive Face UI (2031 experience plane)
- FedRAMP path (if public sector)
- F500 reference customers + procurement demo automation
- Gen10 evolution plane (explicitly deferred)

---

## Team staffing model (suggested 10-person senior squad)

| Role | Focus for next 2 quarters |
|------|---------------------------|
| **Principal Architect** | CI truth, capability registry honesty, cross-plane contracts |
| **Staff Backend (Platform)** | Postgres indexes, billing, policy engine, store scale |
| **Staff Backend (Intelligence)** | Query engine, pgvector memory, delivery telemetry |
| **Staff Frontend** | Org+ dashboard, admin, billing UI |
| **UX Lead** | SSO flows, scan UX, WCAG, enterprise information architecture |
| **Cloud Architect** | HA/DR, residency, private cell, observability pack |
| **Security Engineer** | SAML/OIDC hardening, SIEM, pen-test remediation |
| **SRE** | Release pipeline, SLOs, on-call, runbooks |
| **Product Manager** | Pilot kit, competitive matrix, tier packaging |
| **Developer Advocate** | GitHub App, docs, onboarding, MCP/IDE path |

---

## Features to add (buyer-facing priority)

1. **Self-serve Organization+ onboarding** — SSO, tenant provision, first fleet scan  
2. **In-product billing & usage** — meters, limits, invoices, upgrade path  
3. **Enterprise admin console** — users, roles, audit, policy, data residency  
4. **GitHub/GitLab native experience** — Checks, PR comments, App install flow  
5. **Cross-repo intelligence** — pgvector memory, portfolio dashboards  
6. **Compliance export pack** — SOC evidence, SARIF, SBOM, audit bundle one-click  
7. **Air-gapped installer** — offline wheel + signature verify + local LLM path  
8. **Status page + trust center live** — cert badges, incident comms  
9. **Runtime correlation** — deploy → scan → incident trace in Datadog/Sentry  
10. **Competitive differentiation doc** — matrix vs SonarQube, Snyk, Sourcegraph, Backstage  

---

## Bottom line

Venruk has built an **impressive engineering platform** — broader than most Series A security/devtools companies at the same stage. What is missing for **enterprise production** is not “more architecture documents”; it is:

1. **Operational honesty** (full CI, GA packaging)  
2. **Revenue-ready SaaS** (billing, entitlements, admin UI)  
3. **Buyer trust artifacts** (SOC 2 Type II cert, F500 references)  
4. **Depth over breadth** (98 `partial` ENG capabilities → targeted hardening)  
5. **Calendar/GTM work** that code alone cannot finish  

**Go/no-go today:**  
- **Pilot with 3 design partners:** YES  
- **Sell Enterprise SaaS GA on website:** NO — until P0 closes  
- **Win Fortune 500 RFP on security/compliance claims alone:** NO — until cert + references + SAML/billing story is complete  

If useful, I can turn this into a **quarterly execution board** (epics, owners, dependencies) or a **procurement-facing gap matrix** mapped to your active `BUILD_STATUS_GAP_MATRIX.md` rows.
