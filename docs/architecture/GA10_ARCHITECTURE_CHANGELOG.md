# GA-10 Architecture Change Log

| Version | Date | Change | Author |
|---|---|---|---|
| 1.0 | 2026-06 | Initial GA-10 blueprint (Kernel, ContextBuilder, Capabilities) | Platform Arch |
| **2.0** | **2026-06-26** | **Refinement & freeze — 10 architectural additions** | Principal Arch |

---

## v1.0 → v2.0 Summary

### Added components

| Component | Layer | Purpose |
|---|---|---|
| **CopilotPlanner** | Orchestration | Classify request, select capability/skills, allocate tokens, plan tools — never owns intelligence |
| **CapabilityRegistry** | Extension | Dynamic capability discovery, versioning, dependency graph, marketplace hook |
| **SkillRegistry** | Extension | Reusable AI workflows bound to capabilities; enterprise skill packs |
| **ResponseComposer** | Output | Platform-owned final response — citations, confidence, provenance, structured formats |
| **ConversationPolicy** | Governance | Retention, PII, GDPR, legal hold, approval, compression |
| **CopilotExecution** | Audit / Gen5 input | Immutable per-request execution record |
| **StructuredOutputSpec** | Presentation | JSON, Markdown, IDE objects, PR comments — LLM generates content, platform owns format |
| **Multi-agent seam** | Future | Planner decomposes to agent roles without redesign |

### Refined pipelines

**v1.0:** Conversation → ContextBuilder → PromptAssembler → Provider

**v2.0:** Conversation → **CopilotPlanner** → ContextBuilder → PromptAssembler → **ModelRouter** → Provider → **ResponseComposer** → CopilotResponse

### Unchanged (preserved)

- Copilot philosophy (consumer, not producer)
- Gen1–Gen3 read-only boundary
- Evidence grounding requirement
- ModelProvider ABC + vendor neutrality
- Token budgeting in ContextBuilder (Planner allocates; Builder assembles)
- ConversationSnapshot → Gen3 (append-only)

### Implementation note

Spike code in `src/venruk/copilot/` (Sprint 2) predates v2.0 freeze. Gap audit required before RC certification.

---

## Blockers resolved in v2.0

| Blocker | Resolution |
|---|---|
| Hardcoded capabilities | CapabilityRegistry |
| LLM owns final response | ResponseComposer |
| No Gen5 learning input | CopilotExecution |
| No enterprise conversation governance | ConversationPolicy |
| No marketplace path | Registry + Skill architecture |
| Multi-agent would require redesign | Planner as orchestration seam |

## Remaining (implementation-phase, not architecture)

- Provider streaming protocol details
- Exact JSON schemas per StructuredOutputSpec
- Marketplace signing and certification process (Phase 6 ecosystem)
