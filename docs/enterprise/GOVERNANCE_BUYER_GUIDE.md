# Governance buyer guide (ES7 / MRP-09)

**Audience:** CISO, engineering leadership, procurement

## What Venruk governance delivers

Venruk **governance** (not legacy `policy/`) evaluates scan findings against organizational rules before they reach developers or merge gates.

| Capability | Outcome |
|---|---|
| Policy evaluation | Block/warn on severity, license, architecture rules |
| Override workflow | Documented exception path with audit trail |
| Composed findings | CodeQL/Semgrep SARIF + native reachability in one review |
| Copilot grounding | Governed recommendations cite policy verdicts |

## Policy types

1. **Security** — severity thresholds, secret exposure, injection classes  
2. **License** — OSS license allow/deny lists  
3. **Architecture** — dependency boundaries, forbidden imports  

Templates: `examples/policies/`

## Naming clarity

- User-facing docs say **governance** (`venruk.governance`).
- Legacy `venruk.policy` shim remains for compatibility (ADR-009); new integrations import governance only.

## POC ROI framing

Governance reduces false-positive fatigue by overlaying reachability and org-specific thresholds on composed scanner output — keep existing scanners, unify review workflow.

Cross-ref: [compose-with-codeql.md](../enterprise/compose-with-codeql.md)
