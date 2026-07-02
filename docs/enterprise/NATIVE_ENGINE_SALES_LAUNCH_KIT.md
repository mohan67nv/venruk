# Venruk Native Engine — Sales Launch Kit

**Sprint:** NE-8  
**Audience:** Sales, solutions engineering, security buyers  
**Score:** **8.5/10** native engine · **GATE-NE1 PASS**

---

## Elevator pitch

Venruk is the **engineering intelligence platform built for the AI era** — native deterministic security with **CC-AI-* agent trust rules**, PR delta auth gates, reachability-ranked findings, and **published 116-sample benchmarks** — while composing with CodeQL and Semgrep where depth already exists.

---

## Proof points (evidence-backed)

| Claim | Evidence |
|---|---|
| 100+ OWASP corpus, ≥90% recall | [GATE_NE1_CERTIFICATION.md](../architecture/03-integration/native_engine/GATE_NE1_CERTIFICATION.md) |
| ≤15% FP panel | `gate_ne1_report()` — 0% on 9-panel |
| AI-trust SAST (unique) | CC-AI-001…010 + runtime `prompt_guard` |
| PR delta auth gate (unique) | `--delta-auth` shipped NE-3 |
| Reachability on critical paths | GA-3A hooks — 100% attach on auth/AI corpus |
| Compose-not-replace | [compose-with-codeql.md](compose-with-codeql.md), [compose-packs/](compose-packs/) |

---

## vs SonarQube (honest)

| Sonar strength | Venruk answer |
|---|---|
| 40+ languages | Native Python/JS/IaC + **compose packs** — no lock-in |
| Quality gates | **Security + delta + quality** unified in Venruk policy |
| Compliance reports | GATE-NE1 export + procurement 97.92 platform score |
| AI augmentation | **Native CC-AI-* rules** — not probabilistic-only |

Full matrix: [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md)

---

## vs GHAS / Cursor

| Competitor | Venruk win |
|---|---|
| GHAS CodeQL depth | Compose SARIF + **ranked intelligence layer** |
| Cursor agent review | **Deterministic CC-AI-* + EvidenceBadge** — not noise |
| Flat PR findings | Reachability paths + fleet context + dedup |

---

## Demo flow

1. `venruk scan` — native CC-* findings with reachability badge  
2. `venruk ci --delta-auth` — PR fails on unauthenticated surface  
3. Import CodeQL SARIF — single policy engine  
4. Dashboard — GATE-NE1 benchmark badge on release

---

## Objection handling

**"Do you replace Sonar?"** — We **compose** on language depth; we **win** on AI-trust, delta gates, reachability ranking, and cross-scanner intelligence.

**"How do I trust your scanner?"** — Public 116-sample corpus, GATE-NE1 certification JSON, ≤15% FP panel — re-run on every release.

---

*Product from the future — honest benchmarks, not marketing inflation.*
