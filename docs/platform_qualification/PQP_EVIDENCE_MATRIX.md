# PQP Evidence Matrix

**Rule:** No subjective acceptance. Every row requires a linked artifact.  
**Last updated:** 2026-06-27

---

## Evidence Status Legend

| Status | Meaning |
|---|---|
| Pending | Not collected |
| Draft | Uncertified pre-initialization artifact |
| Collected | Evidence gathered under PQP lifecycle |
| PASS | Reviewed and accepted in RC certification |
| FAIL | Evidence shows failure |

---

## PQP-1 — Repository Validation

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E1-01 | Small repo scan complete | `PQP-1/evidence/small-repo/` | Pending |
| E1-02 | Medium repo scan complete | `PQP-1/evidence/medium-repo/` | Pending |
| E1-03 | Large repo scan complete | `PQP-1/evidence/large-repo/` | Pending |
| E1-04 | Monorepo scan complete | `PQP-1/evidence/monorepo/` | Pending |
| E1-05 | Multi-repo org fleet run | `PQP-1/evidence/multi-repo/` | Pending |
| E1-06 | Scan → store → workspace pipeline | `PQP-1/evidence/pipeline-trace.json` | Pending |
| E1-07 | Review publish smoke (GitHub) | `PQP-1/evidence/github-publish/` | Pending |

---

## PQP-2 — Competitive Benchmark

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E2-01 | SonarQube comparison (same repo) | `PQP-2/evidence/sonarqube/` | Pending |
| E2-02 | Semgrep comparison | `PQP-2/evidence/semgrep/` | Pending |
| E2-03 | CodeQL comparison | `PQP-2/evidence/codeql/` | Pending |
| E2-04 | Trivy comparison | `PQP-2/evidence/trivy/` | Pending |
| E2-05 | Snyk comparison | `PQP-2/evidence/snyk/` | Pending |
| E2-06 | CodeRabbit comparison | `PQP-2/evidence/coderabbit/` | Pending |
| E2-07 | Sourcegraph comparison | `PQP-2/evidence/sourcegraph/` | Pending |
| E2-08 | Summary matrix | [PQP_COMPETITIVE_MATRIX.md](./PQP_COMPETITIVE_MATRIX.md) | Pending |

---

## PQP-3 — Developer Experience

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E3-01 | CLI golden path recording | `PQP-3/evidence/cli/` | Pending |
| E3-02 | VS Code extension workflow | `PQP-3/evidence/vscode/` | Pending |
| E3-03 | MCP tool invocation log | `PQP-3/evidence/mcp/` | Pending |
| E3-04 | REST API latency (explain/impact/reachability) | `PQP-3/evidence/rest-metrics.json` | Pending |
| E3-05 | Developer survey (≥5 participants) | `PQP-3/evidence/survey/` | Pending |

---

## PQP-4 — Enterprise Readiness

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E4-01 | Deployment profile activation (Team+) | `PQP-4/evidence/profiles/` | Pending |
| E4-02 | Fleet registry multi-repo | `PQP-4/evidence/fleet/` | Pending |
| E4-03 | GitHub App install lifecycle | `PQP-4/evidence/github-app/` | Pending |
| E4-04 | Multi-provider publish (GL/Az/BB) | `PQP-4/evidence/publishers/` | Pending |
| E4-05 | DORA export sample | `PQP-4/evidence/dora/` | Pending |
| E4-06 | RFP matrix validation | `PQP-4/evidence/rfp/` | Pending |
| E4-07 | Infrastructure readiness assessment | `PQP-4/evidence/infra/` | Pending |

---

## PQP-5 — Performance & Scalability

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E5-01 | Small repo scan SLA | `PQP-5/evidence/sla-small.json` | Pending |
| E5-02 | Medium repo scan SLA | `PQP-5/evidence/sla-medium.json` | Pending |
| E5-03 | Large repo scan SLA | `PQP-5/evidence/sla-large.json` | Pending |
| E5-04 | Monorepo scan SLA | `PQP-5/evidence/sla-monorepo.json` | Pending |
| E5-05 | Memory peak (RSS) per tier | `PQP-5/evidence/memory/` | Pending |
| E5-06 | API p50/p95/p99 latency | `PQP-5/evidence/api-latency.json` | Pending |
| E5-07 | 1000-repo fleet simulation | `PQP-5/evidence/fleet-1k/` | Pending |

---

## PQP-6 — Architecture Review

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E6-01 | Independent architecture review | `PQP-6/RC_CERTIFICATION.md` | Pending |
| E6-02 | Layering / boundary audit | `PQP-6/evidence/boundaries/` | Pending |
| E6-03 | Frozen generation compliance | `PQP-6/evidence/frozen-audit/` | Pending |
| E6-04 | Draft architecture review (uncertified) | `PQP-6/ARCHITECTURE_REVIEW.md` | Draft |

---

## PQP-7 — Security

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E7-01 | Threat model | `PQP-7/evidence/threat-model/` | Pending |
| E7-02 | SBOM license policy run | `PQP-7/evidence/sbom/` | Pending |
| E7-03 | API auth assessment | `PQP-7/evidence/api-auth/` | Pending |
| E7-04 | RBAC / tenant isolation test | `PQP-7/evidence/rbac/` | Pending |
| E7-05 | Pen test track (or scheduled) | `PQP-7/evidence/pen-test/` | Pending |

---

## PQP-8 — Product Review

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E8-01 | Enterprise CTO review | `PQP-8/RC_CERTIFICATION.md` | Pending |
| E8-02 | Developer adoption assessment | `PQP-8/evidence/devex/` | Pending |
| E8-03 | Security team trust assessment | `PQP-8/evidence/security-trust/` | Pending |
| E8-04 | Draft CTO review (uncertified) | `PQP-6/CTO_PRODUCT_REVIEW.md` | Draft |

---

## PQP-9 — Documentation

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E9-01 | Architecture doc cross-reference audit | `PQP-9/evidence/xref/` | Pending |
| E9-02 | API surface documentation completeness | `PQP-9/evidence/api-docs/` | Pending |
| E9-03 | Onboarding runbook validation | `PQP-9/evidence/onboarding/` | Pending |
| E9-04 | Certification doc consistency | `PQP-9/evidence/cert-docs/` | Pending |

---

## PQP-10 — Future Architecture

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| E10-01 | Phase 6 candidate inventory (from qualification) | [PQP_PHASE6_RECOMMENDATIONS.md](./PQP_PHASE6_RECOMMENDATIONS.md) | Pending |
| E10-02 | Scale stress findings | `PQP-10/evidence/scale/` | Pending |
| E10-03 | Extensibility assessment | `PQP-10/evidence/extensibility/` | Pending |
| E10-04 | Generation 5 readiness gate | `PQP-10/RC_CERTIFICATION.md` | Pending |

---

## Program-Level Evidence

| Evidence ID | Requirement | Artifact | Status |
|---|---|---|---|
| EP-01 | PQP initialization certification | [PQP_INITIALIZATION_RC_CERTIFICATION.md](./PQP_INITIALIZATION_RC_CERTIFICATION.md) | Collected |
| EP-02 | Master qualification report | [PQP_MASTER_REPORT.md](./PQP_MASTER_REPORT.md) | Pending |
| EP-03 | Release certification | [PQP_RELEASE_CERTIFICATION.md](./PQP_RELEASE_CERTIFICATION.md) | Pending |

---

*Evidence only. No opinions without artifacts.*
