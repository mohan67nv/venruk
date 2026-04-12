# ADR-004: Generation 4 Copilot Architecture Refinement & Freeze

**Status:** Frozen (RC1 Certified v2.0.0)  
**Date:** 2026-06-26  
**Deciders:** Principal Architect, AI Architect, Security Architect  
**Supersedes:** GA-10 Blueprint v1.0 (refined, not replaced)  
**Sign-off:** `docs/architecture/02-generations/gen4/G4_FREEZE_SIGNOFF.md`  
**RC Certification:** `docs/architecture/02-generations/gen4/G4_RC_CERTIFICATION_REPORT.md`

---

## Context

Generation 4 (AI Engineering Copilot) blueprint v1.0 was complete but lacked explicit planning, composition, registry, policy, and execution-record layers required for enterprise skill packs, marketplace extensibility, and Gen5 autonomous learning.

Partial implementation (`src/venruk/copilot/`) was started before architecture freeze — it represents a **GA-10A spike**, not certified Gen4.

Gen1, Gen2, Gen3 are permanently frozen. Gen4 must remain a **pure intelligence consumer**.

## Decision

1. **Freeze Generation 4 architecture at v2.0** with ten refinements (see `GA10_ARCH_BLUEPRINT_v2_FROZEN.md`).
2. **Insert CopilotPlanner** before ContextBuilder; **ResponseComposer** after ModelRouter.
3. **Separate CapabilityRegistry** (what platform can do) from **SkillRegistry** (reusable AI workflows).
4. **Introduce CopilotExecution** as the immutable per-request record; Gen5 learns from executions, not raw LLM text.
5. **Introduce ConversationPolicy** for retention, PII, GDPR, legal hold, and enterprise governance.
6. **No Gen1–Gen3 modifications.** ConversationSnapshot feeds Gen3 append-only via public API only.
7. **Implementation sprint may proceed** only after architecture freeze sign-off and gap audit of existing spike code.

## Alternatives Considered

| Alternative | Rejected because |
|---|---|
| Merge Skills into Capabilities | Prevents enterprise skill packs and marketplace without capability proliferation |
| LLM produces final response directly | Breaks trust, citations, structured output, and Gen5 audit requirements |
| Skip CopilotPlanner; intent in ContextBuilder | Couples classification with assembly; blocks multi-agent and tool orchestration |
| CopilotExecution optional | Gen5 cannot learn without immutable execution records |

## Consequences

**Positive:** Gen5 builds on CopilotExecution without redesign; marketplace-ready; multi-agent-ready; TF-6 AI governance satisfied.

**Negative:** Existing spike code requires realignment (not rewrite); larger package surface; more objects to test in RC certification.

**Trade-off:** Slightly more complexity upfront vs. avoiding Gen4 redesign in 12–18 months.

## Platform Impact

| Generation | Impact |
|---|---|
| Gen1–Gen3 | None — read-only consumption |
| Gen4 | Package layout expanded; public API frozen at v2 |
| Gen5 | Consumes CopilotExecution + action audit |
| Trust Foundation | CopilotExecution satisfies TF-17 AI Governance |

## Trust Impact

- **Auditability:** Every request → CopilotExecution + AIDecisionRecord export
- **Explainability:** ResponseComposer attaches citations, confidence, provenance
- **GDPR:** ConversationPolicy drives retention and purge
- **Determinism:** Planner + ContextBuilder remain deterministic; LLM is non-deterministic but bounded

## Freeze Recommendation

**COMPLETE** — GA-10 v2.0 RC1 certified after reject-first audit. See G4_RC_CERTIFICATION_REPORT.md and G4_FREEZE_SIGNOFF.md.
