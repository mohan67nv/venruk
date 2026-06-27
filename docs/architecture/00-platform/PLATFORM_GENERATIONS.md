# Platform Generations — Map & Freeze Index

**Purpose:** Quick reference for which generations exist, where they live in code, and freeze status.

**Detail:** [GENERATIONS_AND_COMPETITIVE_POSITION.md](../04-product/GENERATIONS_AND_COMPETITIVE_POSITION.md)

---

## Generation map

| Gen | Name | Code package | Blueprint | Status |
|---:|---|---|---|---|
| — | Platform Core | `src/venruk/store/`, orchestrator | [01-core/](../01-core/) | Certified |
| 1 | Repository Intelligence | `src/venruk/intelligence/` | GA-7 (historical) | **FROZEN** |
| 2 | Organization Fabric | `src/venruk/fabric/` | [GA8](../02-generations/GA8_ARCH_BLUEPRINT.md) | **FROZEN** |
| 3 | Engineering Learning | `src/venruk/learning/` | [GA9](../02-generations/GA9_ARCH_BLUEPRINT.md) | **FROZEN** |
| 4 | AI Copilot | `src/venruk/copilot/` | [GA10 v2](../02-generations/GA10_ARCH_BLUEPRINT_v2_FROZEN.md) | **✅ FROZEN v2.0** |
| 5 | Autonomous + SaaS | `src/venruk/autonomous/`, `saas/` | [GA11](../02-generations/GA11_ARCH_BLUEPRINT.md) | Pilot |

---

## Integration (composition only)

Gen1–Gen3 engines are frozen. Wiring happens at boundaries only:

- [GEN1_3_WIRING_GUIDE.md](../03-integration/GEN1_3_WIRING_GUIDE.md)
- [Platform Integration Sprint](../03-integration/platform_integration/PLATFORM_INTEGRATION_RC_CERTIFICATION.md) — **✅ FROZEN v1.0**

---

## Releases

See [PLATFORM_RELEASES.md](PLATFORM_RELEASES.md) for RC scores and commit references.
