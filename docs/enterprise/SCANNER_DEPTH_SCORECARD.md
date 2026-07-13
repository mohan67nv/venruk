# Scanner Depth Scorecard — v2 (NE-7 GATE-NE1)

**Date:** 2026-07-01  
**Sprint:** NE-7 — benchmark certification  
**Gate:** GATE-NE1 PASS — 116-sample unified corpus, ≥90% recall

---

## Published recall (native corpus)

| Language | Corpus samples | Recall | Status |
|---|---:|---:|---|
| Python | 106 | **100%** | ✅ Strong |
| JavaScript/TypeScript | 10 | **100%** | ✅ Native pass |
| Infrastructure (Docker/K8s/TF/conf) | 15 entries | **100%** | ✅ CC-INFRA-* |
| Java | 1 beta fixture | beta only | 🔴 compose required |
| Go | 1 beta fixture | beta only | 🔴 compose required |

Run: `pytest tests/benchmark/scanner/test_gate_ne1.py -v`

---

## Rule depth by category

| Category | Rule prefix | Count | Corpus |
|---|---|---:|---|
| Injection + taint | CC-INJ, CC-TNT | 18+ | OWASP v6 |
| Auth / IDOR | CC-AUTH, CC-AUTH-JS | 14 | auth + js manifests |
| API security | CC-API | 8 | api_manifest |
| AI trust | CC-AI | 10 | ai_manifest |
| Privacy | CC-PRV | 10 | privacy_manifest |
| Logic hints | CC-LOGIC | 6 | logic_manifest |
| Infrastructure | CC-INFRA | 18 | infra_manifest |
| Web / headers | CC-WEB, CC-HDR | 12+ | OWASP v6 |

**Python rule count:** 60+ native SAST rules  
**JS/TS rule count:** 12 (CC-JS + CC-AUTH-JS)

---

## Reachability & taint

| Metric | Target | NE-7 result |
|---|---|---|
| GA-3A reachability hook (auth/AI/JS) | ≥80% attach | **100%** |
| Local taint path coverage (CC-TNT fixtures) | measured | **100%** |
| `analysis_complete` badge | shipped | ✅ GA-3A caps documented |

---

## Compose-not-replace (gaps)

| Gap | Compose partner | Doc |
|---|---|---|
| Java/Go depth | CodeQL / Semgrep | `compose-with-codeql.md` |
| Container CVEs | Trivy SARIF import | `TRIVY_COMPOSE_INFRA.md` |
| JS/TS below 60% | Semgrep Pro pack | `compose-with-semgrep` (NE-8) |

When native JS/TS recall falls below 60%, Venruk marks findings with **compose-required** badge rather than inflating native scores.

---

## History

| Version | Date | Corpus | Notes |
|---|---|---|---|
| v1 (MRP-01) | 2026-06-27 | 6 samples | Wave A baseline |
| **v2 (NE-7)** | **2026-07-01** | **116+ unified** | GATE-NE1 certified |
