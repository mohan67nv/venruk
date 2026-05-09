# Venruk Architecture Documentation

Organized by layer. Start with **00-platform** for status, roadmap, and gap matrix.

```
docs/architecture/
├── 00-platform/          Status, roadmap, releases, gap matrix, vision
├── 01-core/              Trust foundation, platform core usage & certification
├── 02-generations/       GA-8 through GA-11 blueprints + Gen4 certification
├── 03-integration/       Gen1–Gen3 wiring, Phase 5/6 plans, platform integration RC
└── 04-product/           Product architecture, tiers, enterprise assessment
```

---

## 00-platform — Platform governance

| Document | Purpose |
|---|---|
| [PLATFORM_STATUS.md](00-platform/PLATFORM_STATUS.md) | Living implementation status |
| [PLATFORM_ROADMAP.md](00-platform/PLATFORM_ROADMAP.md) | Master execution plan (formerly venruk_master_plan) |
| [PLATFORM_RELEASES.md](00-platform/PLATFORM_RELEASES.md) | Frozen releases & RC certifications |
| [PLATFORM_GENERATIONS.md](00-platform/PLATFORM_GENERATIONS.md) | Generation map & freeze index |
| [BUILD_STATUS_GAP_MATRIX.md](00-platform/BUILD_STATUS_GAP_MATRIX.md) | Phase completion & gap tracking |
| [PRODUCT_VISION.md](00-platform/PRODUCT_VISION.md) | North star product vision |
| [ENGINEERING_PRINCIPLES.md](00-platform/ENGINEERING_PRINCIPLES.md) | Engineering principles |
| [PLATFORM_ENGINEERING_CONSTITUTION.md](00-platform/PLATFORM_ENGINEERING_CONSTITUTION.md) | Platform constitution |
| [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md) | Non-code gates (SOC2, pen test, F500) |
| [LESSONS_LEARNED.md](00-platform/LESSONS_LEARNED.md) | Lessons learned |

---

## 01-core — Platform core & trust

| Document | Purpose |
|---|---|
| [TRUST_FOUNDATION.md](01-core/TRUST_FOUNDATION.md) | TF-2 through TF-6 |
| [PLATFORM_CORE_USAGE.md](01-core/PLATFORM_CORE_USAGE.md) | Core usage guide |
| [PLATFORM_CORE_MIGRATION_BLUEPRINT.md](01-core/PLATFORM_CORE_MIGRATION_BLUEPRINT.md) | Core migration |
| [PLATFORM_CORE_V1_CERTIFICATION.md](01-core/PLATFORM_CORE_V1_CERTIFICATION.md) | Core v1 certification |

---

## 02-generations — Generation blueprints

| Document | Purpose |
|---|---|
| [GA8_ARCH_BLUEPRINT.md](02-generations/GA8_ARCH_BLUEPRINT.md) | Generation 2 fabric |
| [GA9_ARCH_BLUEPRINT.md](02-generations/GA9_ARCH_BLUEPRINT.md) | Generation 3 learning |
| [GA10_ARCH_BLUEPRINT_v2_FROZEN.md](02-generations/GA10_ARCH_BLUEPRINT_v2_FROZEN.md) | Gen4 copilot (frozen) |
| [GA11_ARCH_BLUEPRINT.md](02-generations/GA11_ARCH_BLUEPRINT.md) | Gen5 + SaaS |
| [gen4/](02-generations/gen4/) | Gen4 RC certification & freeze sign-off |

---

## 03-integration — Wiring & sprint plans

| Document | Purpose |
|---|---|
| [GEN1_3_WIRING_GUIDE.md](03-integration/GEN1_3_WIRING_GUIDE.md) | Approved wiring points |
| [GEN1_3_WIRING_REVIEW.md](03-integration/GEN1_3_WIRING_REVIEW.md) | Wiring review (post-sprint) |
| [GEN1_3_WIRING_SPRINT_PLAN.md](03-integration/GEN1_3_WIRING_SPRINT_PLAN.md) | Wiring sprint plan |
| [PHASE5_6_WIRING_PLANS_INDEX.md](03-integration/PHASE5_6_WIRING_PLANS_INDEX.md) | Phase 5/6 plan index |
| [PHASE5_SPRINT_PLAN.md](03-integration/PHASE5_SPRINT_PLAN.md) | Phase 5 sprint breakdown |
| [PHASE6_SPRINT_PLAN.md](03-integration/PHASE6_SPRINT_PLAN.md) | Phase 6 sprint breakdown |
| [platform_integration/](03-integration/platform_integration/) | Platform Integration Sprint RC |
| [phase5/](03-integration/phase5/) | Phase 5 architecture (frozen P5-1) |

---

## 04-product — Product & enterprise

| Document | Purpose |
|---|---|
| **[FACE_OF_VENRUK_INDEX.md](04-product/FACE_OF_VENRUK_INDEX.md)** | **Start here for Face / Workspace / Dashboard docs** (nickname lookup) |
| [FACE_FREEZE_v3_ARB_REPORT.md](04-product/FACE_FREEZE_v3_ARB_REPORT.md) | ARB approval — Architecture Freeze v3 (8.4/10, conditional GO) |
| [ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md](04-product/ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md) | Pre-freeze deep review (7.2/10) |
| [VENRUK_PRODUCT_ARCHITECTURE.md](04-product/VENRUK_PRODUCT_ARCHITECTURE.md) | Product architecture |
| [PRODUCT_TIER_AND_ACCESS_MODEL.md](04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md) | Profiles, tiers, pillars |
| [GENERATIONS_AND_COMPETITIVE_POSITION.md](04-product/GENERATIONS_AND_COMPETITIVE_POSITION.md) | Competitive positioning |
| [V1_STABILIZATION_ROADMAP.md](04-product/V1_STABILIZATION_ROADMAP.md) | V1 stabilization |
| [ENTERPRISE_ARCHITECTURE_ASSESSMENT.md](04-product/ENTERPRISE_ARCHITECTURE_ASSESSMENT.md) | Enterprise flaws F1–F12 |

---

## Diagrams

Versioned architecture diagrams: [docs/images/README.md](../images/README.md)
