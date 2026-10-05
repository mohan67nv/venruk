# Phase 5 Product Acceptance Criteria

**Blueprint:** [PHASE5_ARCH_BLUEPRINT.md](PHASE5_ARCH_BLUEPRINT.md)  
**Sprint:** P5-1 (criteria definition); verified P5-8 through P5-13

Every epic defines **Developer**, **Enterprise**, and **Operational** acceptance.

---

## P5-E1 — Specialist depth (static analysis + SBOM)

### Developer acceptance
- [ ] `venruk scan` produces findings with CC-* rule IDs on Python + JS repos
- [ ] `venruk sbom export --format cyclonedx` outputs valid SBOM from last scan
- [ ] License policy violation surfaces in CLI with actionable message

### Enterprise acceptance
- [ ] SBOM export accepted by FOSSA/Snyk import (manual verify)
- [ ] Language matrix ≥80% at Partial+ per [LANGUAGE_COVERAGE_MATRIX.md](foundation/LANGUAGE_COVERAGE_MATRIX.md)
- [ ] No separate SonarQube required for OWASP Top 10 gate categories

### Operational acceptance
- [ ] SLA harness passes medium repo budget
- [ ] Rule pack updates do not require Gen1 redeploy
- [ ] Scan artifacts persisted once (W-E1 path)

---

## P5-E2 — Architecture intel UI + code search

### Developer acceptance
- [ ] Dashboard shows technical debt trend for connected repo
- [ ] `venruk search <symbol>` returns hits (connector or local)
- [ ] Hotspot evolution visible for org with ≥2 snapshots

### Enterprise acceptance
- [ ] Sourcegraph connector documented with auth setup
- [ ] Search never blocks CI (async/degraded mode)
- [ ] Org admin can disable search connector

### Operational acceptance
- [ ] Search p95 ≤3s on reference repo
- [ ] Dashboard reads store only (no cache.json)

---

## P5-E3 — AI code review + DORA export

### Developer acceptance
- [ ] PR comment cites finding ID + file:line
- [ ] `venruk analytics dora export` produces valid JSON schema
- [ ] Recommendation workflow: outcome → propose path demo

### Enterprise acceptance
- [ ] Every AI comment has `CopilotExecution` audit record
- [ ] DORA metrics map to Gen3 outcomes (documented schema)
- [ ] No LLM-only review without evidence block

### Operational acceptance
- [ ] PR review p95 ≤45s (medium PR)
- [ ] DORA export completes ≤30s for 90-day window

---

## P5-E4 — Runtime bridge

### Developer acceptance
- [ ] Datadog test webhook correlates to finding in demo script
- [ ] Sentry test event links stack frame to finding
- [ ] Deploy webhook maps SHA → scan snapshot ID

### Enterprise acceptance
- [ ] Incident payload not stored beyond TF retention policy
- [ ] Correlation audit logged to TF audit JSONL
- [ ] k8s inventory feed optional — no hard dependency

### Operational acceptance
- [ ] Correlation p95 ≤5s
- [ ] Webhook HMAC rejection on invalid signature (test)
- [ ] Idempotent webhook processing

---

## P5-E5 — GitHub/GitLab App

### Flow: Install → Connect → Check → Gate → Merge → Dashboard → Audit

| Step | Developer acceptance | Enterprise acceptance | Operational acceptance |
|---|---|---|---|
| **Install** | App installs on test org | Least-privilege permissions documented | Install audit event logged |
| **Repository connect** | Webhook fires on test repo | RBAC scopes installation to org | Connect ≤30s |
| **Check Run** | PR triggers scan without local CLI | Check completes within SLA | p95 ≤6 min |
| **Policy gate** | CRITICAL reachable finding blocks merge | Policy configurable per org | Policy eval ≤5s |
| **Merge decision** | Pass allows merge; fail blocks | Override requires admin + audit | 100% check parity with CLI gate |
| **Dashboard visibility** | PR status visible in fleet view | Org admin sees all installations | Dashboard load ≤2s |
| **Audit trail** | Check run ID + scan ID in audit log | SOC2-mappable evidence export | 7-year retention path documented |

### GitLab parity (stub)
- [ ] MR comment API posts finding summary
- [ ] Pipeline gate equivalent documented

---

## P5-E6 — Full web dashboard

### Developer acceptance
- [ ] Copilot chat works in dashboard (Org+ profile)
- [ ] Trends panel shows Gen3 data
- [ ] Policy admin CRUD for org policies

### Enterprise acceptance
- [ ] Store-only reads — legacy cache path removed
- [ ] RBAC enforced on all API routes (W-E6)
- [ ] Exec mobile PWA read-only portfolio view (optional)

### Operational acceptance
- [ ] Dashboard p95 load ≤2s
- [ ] No split-brain between CLI and dashboard findings

---

## P5-E7 — IDE extensions

### Developer acceptance
- [ ] MCP: `venruk_explain_finding` returns evidence
- [ ] REST `/explain/{id}` parity with MCP
- [ ] VS Code v0.1: command palette "Explain finding"

### Enterprise acceptance
- [ ] MCP auth token for remote server
- [ ] No source code sent to Venruk cloud without profile consent
- [ ] JetBrains deferred with documented API parity

### Operational acceptance
- [ ] Explain p95 ≤15s
- [ ] MCP server starts ≤3s

---

## P5-E8 — Phase 5 RC certification

### Developer acceptance
- [ ] Golden path test: PR → Check → dashboard → IDE explain
- [ ] All CLI commands documented

### Enterprise acceptance
- [ ] Internal procurement demo 9/10 questions
- [ ] RFP matrix: no separate vendor for security + catalog + PR review at Team+
- [ ] Pen test Critical/High closed

### Operational acceptance
- [ ] `PHASE5_RC_CERTIFICATION_REPORT.md` PASS
- [ ] Gap audit RC1 = 0 at Phase 5 exit
- [ ] Diagrams in `docs/images/version5_phase5_parity/`
