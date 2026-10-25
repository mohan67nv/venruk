# Rule Pack Expansion RFC — Phase 5 Layer 1

**Status:** Accepted (Sprint P5-1)  
**Epic:** P5-E1  
**Blueprint:** [PHASE5_ARCH_BLUEPRINT.md](../PHASE5_ARCH_BLUEPRINT.md)

---

## Problem

Venruk SAST rule coverage is sufficient for MVP but below SonarQube/Semgrep parity for Team+ CI gate procurement. Rule IDs use `CC-*` namespace (frozen). Expansion must not modify Gen1 reasoning engines.

---

## Decision

Expand rule packs **only** under `src/venruk/scanners/sast/rules/` via:

1. **Pack versioning** — `rules/packs/v1/` (current), `v2/` (Phase 5 target)
2. **Language modules** — one module per language family (see [LANGUAGE_COVERAGE_MATRIX.md](LANGUAGE_COVERAGE_MATRIX.md))
3. **Registration** — existing `SASTScanner` discovers packs; no engine fork
4. **Policy binding** — `PolicyEngine` references rule IDs; no inline severity in Gen1

---

## Rule pack structure

```
scanners/sast/rules/
├── packs/
│   ├── v1/          # baseline (frozen IDs)
│   └── v2/          # Phase 5 expansion
│       ├── python/
│       ├── javascript/
│       ├── java/
│       ├── go/
│       ├── terraform/
│       └── ...
├── web_security.py  # existing CC-WEB-*
└── taint.py         # existing CC-TNT-*
```

---

## Expansion targets (P5-2 through P5-3)

| Category | Target rules | Benchmark |
|---|---|---|
| OWASP Top 10 | +40 rules | Semgrep OWASP pack |
| CWE Top 25 | +25 rules | SonarQube security hotspot parity |
| Secrets-adjacent | +10 rules | Complement secrets scanner |
| IaC misconfig | +20 rules | Checkov-class |
| Supply chain | +15 rules | Snyk-adjacent manifest issues |

**Total Phase 5 target:** ≥110 active SAST rules (from ~45 today).

---

## Non-goals

- Custom org rule SDK (Phase 6)
- ML-based rule discovery
- Modifying `intelligence/reasoning/` for SAST

---

## Acceptance (P5-2 exit)

- [ ] Language matrix ≥80% of target languages at "partial+" coverage
- [ ] CI green on expanded pack regression suite
- [ ] SLA harness: medium repo scan within budget

---

## ADR reference

[ADR-005](../../../../adr/ADR-005-phase5-parity-architecture-freeze.md)
