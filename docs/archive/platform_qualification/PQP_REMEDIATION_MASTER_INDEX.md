# PQP Remediation — Master Index

**Status:** Planning rollup — all qualification remediation sprint plans  
**Date:** 2026-06-27  
**Purpose:** Single entry point for the upcoming **Master Remediation Plan** (implementation sequencing across all PQPs)

**Current qualification:** CONDITIONAL PASS — overall **83/100** ([PQP_RELEASE_CERTIFICATION.md](./PQP_RELEASE_CERTIFICATION.md))  
**Target after remediation:** **≥ 85/100** full PASS

---

## Remediation plan registry

| PQP | Name | Score | Cert | Sprint plan | Sprints | Weeks | Target score |
|---|---|---:|---|---|---:|---:|---:|
| PQP-1 | Repository Validation | 92 | PASS | [PQP1_REMEDIATION_SPRINT_PLAN.md](./PQP-1/PQP1_REMEDIATION_SPRINT_PLAN.md) | 4 | 8 | 95 |
| PQP-2 | Competitive Benchmark | 65 | CONDITIONAL | [PQP2_REMEDIATION_SPRINT_PLAN.md](./PQP-2/PQP2_REMEDIATION_SPRINT_PLAN.md) | 6 | 12 | 85 |
| PQP-3 | Developer Experience | 78 | CONDITIONAL | [PQP3_REMEDIATION_SPRINT_PLAN.md](./PQP-3/PQP3_REMEDIATION_SPRINT_PLAN.md) | 6 | 12 | 90 |
| PQP-4 | Enterprise Readiness | 85 | PASS | [PQP4_REMEDIATION_SPRINT_PLAN.md](./PQP-4/PQP4_REMEDIATION_SPRINT_PLAN.md) | 5 | 10 | 92 |
| PQP-5 | Performance & Scalability | 88 | PASS | [PQP5_REMEDIATION_SPRINT_PLAN.md](./PQP-5/PQP5_REMEDIATION_SPRINT_PLAN.md) | 5 | 10 | 92 |
| PQP-6 | Multi-Model Review | 82* | CONDITIONAL | See § PQP-6 below | 48** | 28*** | 85+ |
| PQP-7 | Security | 85 | PASS | [PQP7_REMEDIATION_SPRINT_PLAN.md](./PQP-7/PQP7_REMEDIATION_SPRINT_PLAN.md) | 4 | 8 | 92 |
| PQP-8 | Product Review | 75 | CONDITIONAL | [PQP8_REMEDIATION_SPRINT_PLAN.md](./PQP-8/PQP8_REMEDIATION_SPRINT_PLAN.md) | 6 | 12 | 85 |
| PQP-9 | Documentation | 88 | PASS | [PQP9_REMEDIATION_SPRINT_PLAN.md](./PQP-9/PQP9_REMEDIATION_SPRINT_PLAN.md) | 3 | 6 | 95 |
| PQP-10 | Future Architecture | 80 | CONDITIONAL | [PQP10_REMEDIATION_SPRINT_PLAN.md](./PQP-10/PQP10_REMEDIATION_SPRINT_PLAN.md) | 6 | 12 | 90 |

\* PQP-6 weighted across architecture (82), implementation (78), infra (42–87), enterprise (68–72)  
\*\* PQP-6: IR 10 + AR 12 + IF 12 + ENT 14 = 48 sprint-slots (parallel tracks)  
\*\*\* Critical path ~28 weeks with parallel execution

---

## PQP-6 plans (completed separately)

| Track | Plan | Sprints | Weeks |
|---|---|---:|---:|
| Implementation | [PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md](./PQP-6/PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md) | 10 | 20 |
| Architecture | [PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md](./PQP-6/PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md) | 12 | 24 |
| Infrastructure | [PQP6_INFRASTRUCTURE_REMEDIATION_SPRINT_PLAN.md](./PQP-6/PQP6_INFRASTRUCTURE_REMEDIATION_SPRINT_PLAN.md) | 12 | 26 |
| Enterprise | [PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md](./PQP-6/PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md) | 14 | 28 |

---

## Strategic priorities (cross-PQP)

### 1. Scanner baseline first (PQP-1, PQP-2, PQP-6 ENT)

Both CTO reviews and leadership mandate: **native scan depth is the starting point**, then OSS composition.

| Work | Primary owner | Supporting PQPs |
|---|---|---|
| OWASP benchmark + rule pack | PQP-6 ES1 | PQP-1 P1-S1, PQP-2 P2-S2 |
| OSS `--with` runners + SARIF | PQP-6 ES4–ES5 | PQP-2 P2-S0–S5 |
| Competitive lab (Sonar, CodeQL, Trivy, Snyk) | PQP-2 | PQP-6 ES8 |
| Large-repo detection gap | PQP-1 | PQP-6 ES1 |

### 2. Platform seams before Phase 6 (PQP-10, PQP-6 AR/IR)

| Work | Primary owner | Gate |
|---|---|---|
| WorkspaceService (no orchestrator bypass) | PQP-10 P10-S1 | Phase 6 blocked |
| Job orchestration for fleet | PQP-10 P10-S2 | 1000-repo scale |
| Dashboard auth + Postgres | PQP-6 IF IS3, IS5 | Enterprise SaaS |

### 3. Enterprise trust (PQP-4, PQP-7, PQP-8, PQP-6 ENT)

| Work | Primary owner |
|---|---|
| SSO/OIDC | PQP-4 P4-S1 + PQP-7 P7-S2 |
| Pen test + SOC 2 | PQP-7 P7-S0 + PQP-6 ES11 |
| Design partner pilot | PQP-8 P8-S3 + PQP-6 ES12 |
| Managed SaaS | PQP-6 ES10 + IF IS10 |

---

## Critical path (parallel tracks)

```mermaid
gantt
    title PQP Remediation Critical Path (weeks)
    dateFormat YYYY-MM-DD
    axisFormat %b

    section Scanner
    PQP6 ES0-ES5 Scanner+OSS     :s1, 2026-07-01, 10w
    PQP2 Competitive lab         :s2, 2026-07-01, 12w
    PQP1 Large-repo rules        :s3, 2026-07-01, 4w

    section Platform
    PQP6 IR+AR Orchestrator      :p1, 2026-07-01, 12w
    PQP10 WorkspaceService       :p2, 2026-08-01, 8w
    PQP6 IF Auth+Postgres        :p3, 2026-07-15, 14w

    section DevEx
    PQP3 Golden path             :d1, 2026-07-01, 12w
    PQP9 Onboarding docs         :d2, 2026-09-01, 6w

    section Enterprise
    PQP4 SSO+DR                  :e1, 2026-08-01, 10w
    PQP6 ENT SaaS+Trust          :e2, 2026-10-01, 12w
    PQP8 Pilot                   :e3, 2026-11-01, 8w

    section Performance
    PQP5 Fleet 100/1000          :f1, 2026-09-01, 10w

    section Sign-off
    Master re-qualification      :m1, 2027-01-01, 4w
```

**Estimated calendar:** ~32 weeks with 4–6 engineers parallelized (not 102 sequential sprint-weeks).

---

## Release certification conditions — remediation mapping

From [PQP_RELEASE_CERTIFICATION.md](./PQP_RELEASE_CERTIFICATION.md):

| Condition for full PASS (85+) | Remediation owner |
|---|---|
| 1. Complete competitive lab (Sonar, CodeQL, Trivy, Snyk) | **PQP-2** P2-S0–S1 |
| 2. Live enterprise pilot validation | **PQP-8** P8-S3–S4 + **PQP-6 ES12** |
| 3. WorkspaceService architecture seam | **PQP-10** P10-S1–S2 + **PQP-6 IR S2** |
| 4. Observability stack deployment | **PQP-6 IF IS6** + **PQP-10** P10-S4 |

---

## Finding count summary

| PQP | RC1 | V1 | Low | Total open |
|---|---:|---:|---:|---:|
| PQP-1 | 0 | 2 | 2 | 4 |
| PQP-2 | 0 | 3 | 1 | 4 |
| PQP-3 | 0 | 5 | 0 | 5 |
| PQP-4 | 0 | 3 | 0 | 3 |
| PQP-5 | 0 | 3 | 0 | 3 |
| PQP-6 | ~15+ | ~80+ | ~20+ | ~115+ (4 plans) |
| PQP-7 | 0 | 2 | 0 | 2 |
| PQP-8 | 0 | 2 | 0 | 2 |
| PQP-9 | 0 | 1 | 1 | 2 |
| PQP-10 | 0 | 2 | 0 | 2 |
| **Total (excl. PQP-6 detail)** | **0** | **23** | **4** | **27** |

PQP-6 consolidates implementation, architecture, infrastructure, and enterprise findings from dual-model reviews.

---

## Recommended execution waves

### Wave A — Foundation (Weeks 1–8)

**Start immediately, parallel:**

| Track | Plans |
|---|---|
| Scanner | PQP-6 ES0–ES2, PQP-1 P1-S1, PQP-2 P2-S0 |
| CI/Quality | PQP-6 IR S0–S1 |
| DevEx quick wins | PQP-3 P3-S0 |

### Wave B — Platform hardening (Weeks 9–18)

| Track | Plans |
|---|---|
| Orchestrator + WorkspaceService | PQP-6 IR S2, AR AS2, PQP-10 P10-S1–S2 |
| Infra auth/store | PQP-6 IF IS1–IS5 |
| OSS integration | PQP-6 ES4–ES5, PQP-2 P2-S1–S3 |
| Performance | PQP-5 P5-S0–S2 |

### Wave C — Enterprise readiness (Weeks 19–28)

| Track | Plans |
|---|---|
| SaaS + SSO | PQP-6 ES10, IF IS10, PQP-4 P4-S1–S2 |
| Trust + GTM | PQP-6 ES11, PQP-7 P7-S0–S1, PQP-8 P8-S2 |
| Pilot | PQP-8 P8-S3–S4, PQP-6 ES12 |
| Fleet scale | PQP-5 P5-S3, PQP-10 P10-S3, IF IS11 |

### Wave D — Sign-off (Weeks 29–32)

| Task | Owner |
|---|---|
| All PQP re-qualification runs | Program |
| Master scorecard update | PQP_SCORECARD |
| Full PASS release certification | Review Board |
| Phase 6 implementation kickoff | Architecture Board |

---

## Master plan — COMPLETE

**[PQP_MASTER_REMEDIATION_PLAN.md](./PQP_MASTER_REMEDIATION_PLAN.md)** — unified execution plan:

1. ✅ 22 deduped master epics (MR-E01–MR-E22)
2. ✅ 16 master sprints (MRP-01–MRP-16) across Waves A–D (32 weeks)
3. ✅ 182 findings with epic → sprint → owner → gate traceability
4. ✅ 5 binding go/no-go gates (GATE-A1 through GATE-D2)
5. ✅ MRP-16 sign-off checklist — zero findings untouched
6. ✅ Team capacity model (~7.25 FTE)

---

## Quick links

| Document | Path |
|---|---|
| Qualification status | [PQP_STATUS.md](./PQP_STATUS.md) |
| Scorecard | [PQP_SCORECARD.md](./PQP_SCORECARD.md) |
| Risk register | [PQP_RISK_REGISTER.md](./PQP_RISK_REGISTER.md) |
| Phase 6 register | [PQP_PHASE6_RECOMMENDATIONS.md](./PQP_PHASE6_RECOMMENDATIONS.md) |
| Platform improvement program | [MASTER_PLATFORM_IMPROVEMENT_PROGRAM.md](../platform_improvement/MASTER_PLATFORM_IMPROVEMENT_PROGRAM.md) |
| OSS integration strategy | [external-integration-strategy.md](../vision/external-integration-strategy.md) |

---

*PQP Remediation Master Index — ready for Master Plan synthesis*
