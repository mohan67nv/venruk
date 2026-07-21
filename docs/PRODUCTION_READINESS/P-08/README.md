# Sprint P-08 — Enterprise Operations + PR Velocity GA

**Status:** **PLANNED**  
**Master plan:** [§ P-08](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-08--enterprise-operations)  
**Intel schema spec:** [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md)

---

## Sprint goal

Enterprise buyer readiness + **PR-01 GitHub App GA** (G-23). OIDC-only; SAML post-GA.

**Primary wedge:** PR bot is the **front door**, not the product. Brand = governed loop + fix-with-proof + ≤3 comments/PR + passport readiness fields.

---

## Master-plan deliverables (summary)

1. OIDC production profile
2. Settings admin surfaces (M021, M030–M034, M037)
3. Compliance face mode (M017)
4. **GitHub App GA (PR-01)** — webhook, Check, PR comment < 3 min
5. PR-03 sandbox, PR-04 fix-on-PR, PR-05 policy UX (parallel)
6. Fleet admin UI
7. Entitlements enforced on App + MCP + copilot (**founder commitment**)

Full list: master plan § P-08.

---

## INTEL Bucket 2 — approved scope

**Subordinate to PR-01.** If PR-01 slips, drop order:

1. **Drop first:** INTEL-B2-5 (policy packs)
2. **Drop second:** INTEL-B2-4 (vaccine stub)
3. **Never drop:** INTEL-B2-3 (passport), INTEL-B2-6 (noise budget), INTEL-B2-9 (tier gates)

| ID | Deliverable | Modules | Priority |
|----|-------------|---------|----------|
| **INTEL-B2-3** | Passport v2 provenance + policy_evidence slots | `product/knowledge/models.py`, `passport.py` | **Protected** |
| **INTEL-B2-6** | `.venruk.yml` `review_agent.max_comments: 3` + projection cap | `core/config.py`, `projections/builder.py` | **Protected** |
| **INTEL-B2-9** | MCP `invoke_tool` entitlement check; GitHub App tier gate; copilot kernel (complete P-06 start) | `mcp_server.py`, `github_app/`, `copilot/kernel.py` | **Protected** |
| **INTEL-B2-5** | Policy-pack JSON v1 + loader stub | `governance/policy_packs/` | Droppable 1st |
| **INTEL-B2-4** | Fleet vaccine schema stub + `anonymization_class` | `fleet_pattern_aggregator.py` | Droppable 2nd |

Field shapes: [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md).

---

## Founder decisions (P-08 relevant)

| Topic | Decision |
|-------|----------|
| Noise budget | Default **3/PR** permanent brand; configurable Pro+ |
| EU AI Act | Readiness fields only at GA; full compiler = enterprise deal |
| Herd immunity B5 | Enterprise opt-in only; legal parked; B2-4 schema keeps door open |
| Intent tracker | **GitHub Issues first** (reuse App auth), Linear second, Jira enterprise |
| Autonomy credit B4 | **Agents-only** separate lanes at launch; no human scoring (EU risk) |
| Post-GA ship #1 | B6 Provenance Passport crypto/verify |
| Post-GA ship #2 | M1 MCP HTTP productization |
| Post-GA squad | **Platform Velocity** (not DPO first) |

---

## Acceptance (INTEL + PR)

- [ ] PR-01: Install App → Check + comment on test org PR
- [ ] B2-6: Config default 3; projection respects cap
- [ ] B2-3: Passport JSON includes optional provenance block (unsigned)
- [ ] B2-9: MCP denied when tier lacks entitlement (test fixture)
- [ ] Copilot + App gated per manifest — no silent bypass

---

## Dependencies

**P-06**, **P-07**, **P-02** settings shell

---

END
