# F500 reference case study template (P6-12 / P6-E4)

**Purpose:** GTM enablement for 3+ anonymized Fortune 500 references (sales-owned logos).  
**Pattern:** Based on [PILOT_CASE_STUDY.md](./PILOT_CASE_STUDY.md).

---

## {{ORGANIZATION}} (anonymized)

**Industry:** {{industry}}  
**Engineering headcount:** {{size}}  
**Duration:** {{weeks}} weeks  
**Deployment:** {{saas | on-prem | hybrid}} — {{profile: Organization | Enterprise}}

### Challenge

{{1–2 paragraphs: fragmented tools, compliance drivers, scale pain}}

### Approach

- {{repos connected}} repos to fleet materialization
- {{governance}} — PR gate / reachability / policy packs
- {{identity}} — SSO (OIDC/SAML), RBAC profile
- {{2031}} — adaptive workspace, memory recall, threat intel (Enterprise)

### Results

| Metric | Baseline | End state | Delta |
|---|---:|---:|---:|
| PR review time (governed findings) | {{min}} | {{min}} | **{{pct}}** |
| Developer NPS | — | {{score}} | Target ≥ 40 |
| False positive vs baseline scanner | — | {{pct}} | Within cap |
| Fleet repos | {{n}} | {{n}} | Target met |

### Quote (anonymized)

> "{{customer quote — focus on consolidation, reachability, or fleet learning}}"

### Evidence (internal)

- Pilot metrics JSON under `docs/platform_qualification/PQP-*/evidence/`
- Procurement FAQ cross-links: SOC 2, pen test, SSO review

### Procurement FAQ

| Question | Answer |
|---|---|
| SOC 2? | {{observation status + link}} |
| Pen test? | {{cycle + link}} |
| Data residency? | {{EU/US cell or on-prem}} |
| FedRAMP? | Path doc only — [FEDRAMP_PATH.md](../compliance/FEDRAMP_PATH.md) |

### Next step

{{expansion motion — MSA, fleet scale, marketplace connectors}}

---

## Publishing checklist

- [ ] Legal approved anonymization
- [ ] No customer logos without written consent
- [ ] Metrics verified against outcome benchmark opt-in data (P6-9)
- [ ] Linked from sales deck + Trust Center draft
