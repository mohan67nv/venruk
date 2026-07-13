# Compose Packs — Native Engine Gap Coverage

**Sprint:** NE-8  
**Strategy:** [COMPOSE_NOT_REPLACE.md](../sales/COMPOSE_NOT_REPLACE.md) (if present) · [compose-with-codeql.md](../compose-with-codeql.md)

Venruk ships **native** rules where we differentiate; **compose packs** cover language/symbolic gaps without lock-in.

---

## Pack index

| Pack | File | Covers |
|---|---|---|
| Semgrep native gap | `semgrep-native-gap.yaml` | Java/Go/logic depth |
| Test gap regression | `test-gap-coverage.yaml` | CI regression for compose paths |
| Logic (NE-5) | `../../src/venruk/scanners/rulepack/packs/compose-logic-semgrep.yaml` | CC-LOGIC hints |

---

## Usage

```bash
# Run Semgrep with native-gap pack alongside Venruk
semgrep scan --config docs/enterprise/compose-packs/semgrep-native-gap.yaml .
venruk scan import-sarif semgrep.sarif
venruk scan --external
```

```bash
# CodeQL compose (see workflow template)
# .github/workflows/venruk-with-codeql.yml
```

---

## Honest badges

When native recall <60% on a language panel, Venruk marks **compose-required** in SCANNER_DEPTH_SCORECARD v2 rather than inflating native scores.
