# GA-10 Architecture Decision Summary

**Date:** 2026-06-26  
**Status:** Accepted for freeze  
**Full blueprint:** [GA10_ARCH_BLUEPRINT_v2_FROZEN.md](GA10_ARCH_BLUEPRINT_v2_FROZEN.md)

---

## Ten refinements — decision table

| # | Component | Decision | Rationale |
|---:|---|---|---|
| 1 | **CopilotPlanner** | Insert before ContextBuilder | Separates orchestration from assembly; enables multi-agent without redesign |
| 2 | **CapabilityRegistry** | Dynamic registration with versioning + DAG | Marketplace + enterprise packs; no hardcoded capabilities |
| 3 | **Skill architecture** | Skills ≠ Capabilities | Capabilities = domain; Skills = reusable workflows within domain |
| 4 | **ResponseComposer** | Platform owns final response | Trust, citations, structured output, no-evidence override |
| 5 | **ConversationPolicy** | Pre/post governance on every request | GDPR, PII, legal hold, retention, sensitive repos |
| 6 | **CopilotExecution** | Immutable record per request | Gen5 learning input; TF-17 AI governance |
| 7 | **SkillRegistry** | Parallel to CapabilityRegistry | Enterprise skill packs; enable/disable; dependency resolution |
| 8 | **Marketplace readiness** | Registry contracts only | Third-party capabilities/skills without Gen4 redesign |
| 9 | **Structured output** | OutputFormat enum + templates | LLM = content; platform = presentation |
| 10 | **Multi-agent readiness** | Planner as orchestration seam | No agents in Gen4; architecture verified |

---

## Key invariants (non-negotiable)

1. Gen4 is an **intelligence consumer** — never a producer  
2. Gen1, Gen2, Gen3 are **read-only** at all boundaries  
3. LLM output is **raw input** — ResponseComposer produces CopilotResponse  
4. Missing evidence → canonical no-evidence response (Composer override)  
5. Every request → CopilotExecution (append-only)  
6. ConversationSnapshot → Gen3 via **public API only**

---

## Spike code vs frozen architecture

Sprint 2 code (`src/venruk/copilot/`) implements ~**35% of GA-10A v2.0**:

| v2.0 component | Spike status |
|---|---|
| CopilotKernel (facade) | ⚠️ Partial — missing Planner/Composer pipeline |
| ContextBuilder | ✅ Basic |
| PromptAssembler | ✅ Basic |
| ModelRouter | ⚠️ Partial |
| EvidenceResolver | ⚠️ Partial |
| Capabilities (hardcoded) | ⚠️ Must migrate to CapabilityRegistry |
| ConversationEngine | ⚠️ Missing ConversationPolicy |
| ResponseComposer | ❌ Missing |
| CopilotPlanner | ❌ Missing |
| SkillRegistry / Skills | ❌ Missing |
| CopilotExecution | ❌ Missing (AIDecisionRecord is subset only) |
| ConversationPolicy | ❌ Missing |

**Action:** Gap audit on Day 1 of GA-10A sprint — realign, do not delete Gen1–3 wiring.

---

## Freeze verdict

| Question | Answer |
|---|---|
| Freeze architecture? | **YES** (v2.0) |
| Redesign required for implementation? | **NO** — realign spike |
| Gen5 compatible? | **YES** via CopilotExecution |
| Start PR copilot / PostgreSQL marathon now? | **NO** — complete GA-10A v2.0 first |
