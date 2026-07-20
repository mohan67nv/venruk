# Future Native Engine Plans

**Status:** Planning / reference  
**Date:** June 2026  
**Scope:** Native scan posture, roadmap context, and rule-growth priorities  
**Note:** Wave B is not started. This document is guidance only — no implementation implied.

---

## Executive summary

Venruk has **10 scanner plugins** (9 native domains + 1 external bridge). The **native SAST core is real and passing its Wave A gate**, but it is still **early-stage vs Semgrep/CodeQL scale** — a strong foundation, not yet a standalone industry-grade engine. That is the right place to be if the plan is benchmark-driven rule growth plus a Gen5 learning layer, not Wave B expansion.

**Strategic position:** Differentiation is not “most rules today.” It is **native scan + correlation + reachability + decisions**. The native engine is **good enough to dogfood and gate**; it is **not yet good enough to drop Semgrep**. The long-term goal is an owned native scan core, with AI (post-Gen5) assisting rule growth — not replacing benchmark discipline.

---

## How many base scans do we have?

**10 registered scanner modules** (`pyproject.toml` entry points):

| # | Scanner | Domain |
|---|---------|--------|
| 1 | `secrets` | Credentials, entropy, verification |
| 2 | `sast` | Native static security (Python-first + JS/TS) |
| 3 | `quality` | Complexity, duplication, dead code |
| 4 | `dependencies` | CVE / supply chain (OSV) |
| 5 | `architecture` | Coupling, anti-patterns |
| 6 | `config_audit` | Config hardening |
| 7 | `docker` | Dockerfile security |
| 8 | `kubernetes` | K8s manifests |
| 9 | `terraform` | IaC |
| 10 | `external` | Ingest bridge (Semgrep, Trivy, Gitleaks via `--with`) |

**Scan profiles** pick subsets — e.g. `developer` runs 4 modules, `enterprise` runs 9. So “base scans” = **9 native engines + 1 compose/ingest layer**, not one monolithic scanner.

`venruk scan` runs whatever profile/modules you choose. It is **not** the same surface as the internal engineering lint dashboard (`make tech-debt-dashboard` / `scripts/venruk_dashboard.py`).

---

## How strong is the native scan?

### SAST rule inventory (core moat)

Documented in `docs/rules/rule-catalogue.md`:

| Category | Rules | Examples |
|----------|-------|----------|
| CC-INJ (injection) | 13 | SQL, cmd, path, SSRF, XXE, deserialization |
| CC-TNT (taint) | 5 | param → SQL/cmd/path/SSRF/eval sinks |
| CC-CRY (crypto/secrets) | 6 | hardcoded creds, weak hash/cipher |
| CC-TLS | 7 | verify=False, weak protocols |
| CC-CFG | 11 | debug, chmod, Django misconfig |
| CC-IMP | 17 | dangerous imports |
| CC-WEB | 10 | JWT, CORS, template injection |
| CC-JS | 8 | JS/TS rules |
| **Total (catalogued)** | **~77** | |

**Plus ES3 beta:** Java (`CC-JVA-*`) and Go (`CC-GO-*`) — regex line scanners (~2 rules each), not full AST engines yet.

### Measured quality (Wave A / GATE-A1)

Evidence: `docs/enterprise/GATE_A1_SCANNER_REPORT.md`, `tests/benchmark/scanner/manifest.json`, engineering dashboard.

| Metric | Current | Gate |
|--------|---------|------|
| OWASP recall (manifest v4) | **100%** (16/16 Python samples) | ≥60% |
| Taint benchmark paths | **3/3 (100%)** | — |
| Java corpus (beta) | PASS (1 sample) | beta |
| Go corpus (beta) | PASS (1 sample) | beta |
| Precision on manifest | 100% | — |

**Honest read:** The gate is real and passing, but the corpus is **small and synthetic** (16 Python files). That proves the engine works on known patterns; it does **not** yet prove Semgrep-class recall on messy production code.

### Native vs composed mode

| Mode | Role |
|------|------|
| **Native-only** | AST + taint + ~77 rules — long-term moat |
| **Composed** | `venruk scan . --with semgrep,trivy,gitleaks` — OSS fills gaps while native grows |

Native-first principle (vision): every major scanner category should be benchmarked for precision, recall, FP/FN, performance, and explainability. Composed mode is a bridge, not the destination.

---

## Where we are standing (June 2026)

```
Wave A (MRP-01 → MRP-04)     ✅ Complete — GATE-A1 PASS
Native SAST depth            🟡 Strong Python OWASP baseline, small corpus
Multi-language native        🟡 JS/TS partial; Java/Go beta regex only
Rule count vs industry       🔴 ~80 vs Semgrep’s 1000s
Intelligence stack           🟢 Ahead of scan depth — graph, reachability, correlation, workspace
Learning → native (Gen5)     ⬜ Vision — learning layer exists (Gen3), not wired to rule gen yet
Wave B                       ⬜ Not started
```

Layer 1 (Detection Platform) is ~75% in the broader platform assessment; the **intelligence layers above scanning are further along than raw native rule depth**. That is acceptable for Wave A if native growth stays the compounding lever.

---

## Generations — how learning fits

| Gen | Focus | Status |
|-----|-------|--------|
| Gen1 | Repository intelligence | Done |
| Gen2 | Organization intelligence | Done |
| Gen3 | Engineering learning (`venruk.learning`) | Built — trends, patterns, feedback |
| Gen4 | AI Copilot | Prototype |
| Gen5 | Autonomous engineering | Future |
| **After Gen5** | **AI-assisted native rule growth** | Stated direction |

Gen3 learning today tracks trends, patterns, and outcomes — **not** auto-writing SAST rules. Wiring AI to propose, tune, and validate rules is a **future** capability and must sit on top of benchmark + FP discipline, not replace it.

**Future vision (no implementation now):** The learning layer will use AI to help the native engine — suggesting rules from FP/FN feedback, prioritizing OWASP gaps, and improving precision — while humans and gates retain authority over what ships.

---

## Implementation priorities (when we choose to act)

Do not start Wave B for these. When native scan investment is approved, prioritize in this order:

### 1. Grow the benchmark before the rule count

Add 20–50 real snippets (from our own FP/FN, CVE fixes, Bandit/Semgrep diffs) **before** shipping new rules. Recall on 16 files is necessary but not sufficient.

### 2. Expand taint before pattern sprawl

`CC-TNT` is the moat vs regex-only tools. More inter-procedural, alias, and sanitizer cases beat ten more `CC-INJ` string-match rules.

### 3. Rule additions by OWASP gap

Highest ROI next categories:

- Auth / session (A07)
- Logging / injection (A09)
- More deserialization variants (A08)
- File upload / path edge cases (A01)

### 4. FP protocol before scale

Every new rule needs: manifest positive sample, negative (clean) sample, recall gate update. **No rule without a test.** (See MRP-04 FP protocol.)

### 5. Java / Go: tree-sitter path, not more regex

Beta regex proved the corpus hook; next step is proper parsers, not unbounded `CC-JVA-*` / `CC-GO-*` line rules.

### 6. Keep lint debt and SAST strength separate

~3663 ruff issues = code hygiene. Native scan strength = benchmark recall + production FP rate. Separate scorecards.

### 7. Wave B stays parked

`check-full`, broader CI expansion, etc. can wait. Native rule quality is the lever that compounds.

---

## What we should always remember

1. **Keep improving and enhancing quality** — measured on benchmark corpus and real FP/FN, not rule count alone.
2. **Scale by adding rules to the native engine** — that is the product moat over years.
3. **Own the native scan core** — composed OSS is a bridge; native AST + taint + CC-* catalogue is the destination.
4. **Learning + AI comes after Gen5** — assists the engine; does not skip gates or benchmarks.
5. **Suggest before implementing** — any new rule category or corpus expansion should be agreed before code lands.

---

## Related documents

| Document | Purpose |
|----------|---------|
| [architecture/04-product/FACE_OF_VENRUK_INDEX.md](architecture/04-product/FACE_OF_VENRUK_INDEX.md) | Face / Workspace doc lookup |
| [architecture/04-product/FACE_FREEZE_v3_ARB_REPORT.md](architecture/04-product/FACE_FREEZE_v3_ARB_REPORT.md) | Face architecture freeze ARB (8.4/10) |
| `docs/rules/rule-catalogue.md` | CC-* rule inventory |
| `docs/enterprise/GATE_A1_SCANNER_REPORT.md` | Wave A scanner gate evidence |
| `tests/benchmark/scanner/manifest.json` | OWASP recall corpus v4 |
| `docs/vision/competitive-position.md` | Layer-by-layer honest assessment |
| `docs/vision/vision.md` | Native-first principle |
| `docs/engineering/dashboard.md` | Live dogfood metrics (recall, taint, runners) |

---

## Decision log

| Date | Decision |
|------|----------|
| 2026-06 | Capture native engine posture and future priorities in this doc |
| 2026-06 | Wave B not started; native growth is parallel track, not blocked by Wave B prep |
