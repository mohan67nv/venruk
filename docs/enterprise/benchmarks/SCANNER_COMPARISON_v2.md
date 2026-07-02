# Scanner Comparison v2 — Native Engine Launch

**Sprint:** NE-8  
**Status:** Sales-ready (GATE-NE1 certified)  
**Supersedes:** [SCANNER_COMPARISON.md](SCANNER_COMPARISON.md) (MRP-10 preview)

---

## Executive summary

| Platform | Native SAST | AI-trust rules | Reachability rank | PR delta gate | Published benchmark |
|---|---|---|---|---|---|
| **Venruk NE-8** | ✅ Python/JS/IaC | ⭐ CC-AI-* | ⭐ GA-3A | ⭐ `--delta-auth` | ⭐ 116 samples |
| SonarQube | ✅ 40+ langs | 🟡 aug only | 🟡 partial | 🟡 quality | undisclosed |
| GHAS / CodeQL | 🟡 ~6 langs | 🟡 Copilot | 🟡 | 🟡 | undisclosed |
| Semgrep | 🟡 patterns | ❌ | 🟡 | ❌ | undisclosed |
| Snyk | 🟡 SCA-first | ❌ | 🟡 | ❌ | undisclosed |

---

## Capability matrix

| Capability | Venruk NE-8 | SonarQube | GHAS | Semgrep |
|---|---|---|---|---|
| Auth / IDOR (`CC-AUTH-*`) | ✅ native | ✅ | 🟡 CodeQL | 🟡 custom |
| API security (`CC-API-*`) | ✅ native | ✅ | 🟡 | 🟡 |
| AI agent trust (`CC-AI-*`) | ⭐ unique | 🟡 | 🟡 | ❌ |
| Privacy in code (`CC-PRV-*`) | ✅ native | 🟡 | 🟡 | 🟡 |
| Infrastructure (`CC-INFRA-*`) | ✅ + Trivy compose | ✅ | 🟡 split | 🟡 |
| Logic flaws | 🟡 patterns + hints | ✅ symbolic | 🟡 | ❌ |
| Cross-scanner dedup | ⭐ native | ❌ | ❌ | ❌ |
| Fleet / portfolio policy | ⭐ native | 🟡 | ❌ | ❌ |
| SARIF compose hub | ⭐ CodeQL/Trivy/Semgrep | partial | GitHub-only | export only |

---

## Compose strategy (honest gaps)

| Language / surface | Native | Compose partner |
|---|---|---|
| Python | ✅ 60+ rules | Semgrep optional |
| JavaScript/TypeScript | ✅ 12 rules | Semgrep for gap fill |
| Java / Go | 🔴 beta line rules | **CodeQL required** |
| Container CVEs | 🔴 | **Trivy SARIF** |
| Deep symbolic logic | 🟡 hints | Semgrep Pro packs |

Templates: [compose-packs/](../compose-packs/) · [compose-with-codeql.md](../compose-with-codeql.md)

---

## Benchmark honesty

- **116** vulnerable samples in GATE-NE1 corpus  
- **100%** native recall on certification set  
- **0%** FP on expanded panel  
- Re-run: `pytest tests/benchmark/scanner/test_gate_ne1.py`

Evidence: [GATE_NE1_CERTIFICATION.md](../../architecture/03-integration/native_engine/GATE_NE1_CERTIFICATION.md)

---

## When to choose Venruk

Choose Venruk when the buyer needs **AI-era security + engineering intelligence** — not just another flat SAST list. Venruk wins when:

- AI/agent code paths need **deterministic** trust rules  
- PR workflow needs **delta auth** and reachability-ranked CRITICALs  
- Security + quality + fleet policy must **unify** in one platform  
- Honest **published benchmarks** matter for procurement

*Scanner Comparison v2 — NE-8 launch — evidence-backed positioning*
