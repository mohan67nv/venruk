# Native Engine Assessment — Venruk vs Cursor Security vs GitHub Advanced Security

**Version:** 1.0  
**Date:** 2026-07-01  
**Author:** Principal Architect (2031 lens)  
**Purpose:** Sprint planning input — assess native scan/rule engine strength, compare to Cursor Security Agents and GitHub Advanced Security, identify improvement room without implementation.  
**Status:** Strategic reference (not a commitment to build everything listed)

---

## Executive summary

Venruk’s **native scanning engine is real and Python-strong**, but it is **not yet a peer to Cursor Security or GitHub Advanced Security on PR-time security breadth**. Venruk wins where the product is an **engineering intelligence platform** (correlation, reachability, policy, fleet, workspace) — not where the buyer asks for **deepest SAST in every language**.

| Lens | Venruk today | Cursor Security (2026) | GitHub Advanced Security |
|---|---|---|---|
| **Primary job** | Unified intelligence + governance | PR security agent (delta-focused) | Platform-native code/supply-chain security |
| **Native SAST depth (Python)** | **7/10** — 60+ rules, taint Phase 1, OWASP corpus 100% recall | N/A (agent reasoning, not rule catalog) | **9/10** via CodeQL |
| **Native SAST depth (JS/TS)** | **4/10** — 8 AST + 3 v2 pack rules | Agent covers via LLM + patterns | **8/10** CodeQL |
| **Native SAST depth (Java/Go)** | **2/10** — beta regex only | Agent-assisted | **8–9/10** CodeQL |
| **Secrets** | **7/10** — provider patterns + entropy + optional git history | Covered in “Cryptography & Secrets” | **8/10** — push protection + scanning |
| **Supply chain / deps** | **5/10** — OSV + pinning; not Snyk-class DB | Partial via compose | **8/10** — dependency review + Dependabot |
| **Logic / business flaws** | **1/10** — almost no native coverage | **Strong** — dedicated “Logic Flaws” category | **6/10** — CodeQL dataflow on some patterns |
| **Auth / IDOR / access control** | **3/10** — JWT/CORS/assert; no IDOR engine | **Strong** — dedicated category | **7/10** — CodeQL auth queries |
| **API security** | **2/10** — no mass assignment, rate limit, exposure rules | **Strong** — dedicated category | **6/10** |
| **AI / agent trust boundaries** | **4/10** — copilot `prompt_guard` + pen test; **no scan rules** | **⭐ Leader** — dedicated category | **3/10** — emerging Copilot features |
| **Infrastructure / cloud misconfig** | **6/10** — Docker/K8s/Terraform + config_audit | **Strong** — IAM/RBAC/cloud defaults | **7/10** — + platform integration |
| **Reachability / exploitability** | **⭐ 8/10** — GA-3A path analysis | Not primary focus | **7/10** |
| **Multi-engine correlation** | **⭐ 9/10** — native + Semgrep/Trivy/Gitleaks/SARIF | Single-agent view | Partial (multiple GHAS products) |

**Bottom line for next sprint planning:**

1. **Do not try to out-CodeQL CodeQL** on depth — continue **compose-not-replace** for Java/Go/JS depth.
2. **Do close the gaps Cursor explicitly sells** — especially **logic flaws, API security, auth/IDOR, AI agent trust** — because Venruk’s 2031 story is AI-native engineering intelligence.
3. **Double down on moat** — reachability-ranked findings, cross-scanner dedup, policy + fleet context, evidence-backed remediation — things neither Cursor nor GHAS unify.

**Composite native engine score (security-only, July 2026):** **5.8/10** vs Cursor agent coverage **~7.5/10** (breadth) vs GHAS **~8/10** (depth + platform).

**Composite Venruk product score (scan + intelligence, procurement-complete):** **7.9/10** — aligns with 97.92/100 procurement sign-off for platform, not for “best SAST on market.”

---

## Methodology

### What was reviewed

- Venruk native code: `src/venruk/scanners/**`, rule packs, secrets, dependencies, IaC, benchmarks
- Cursor Security Agents “Built-in Checks” (user screenshots, June 2026) — two taxonomy variants
- GitHub Advanced Security public capability model (CodeQL, secret scanning, dependency review, push protection)
- Internal docs: `GATE_A1_SCANNER_REPORT.md`, `SCANNER_DEPTH_SCORECARD.md`, `COMPOSE_NOT_REPLACE.md`, `VENRUK_PRODUCT_ASSESSMENT_2026-07.md`

### Rating legend

| Symbol | Meaning |
|---|---|
| ✅ **Strong** | Native rules + tests; production-ready for category |
| 🟡 **Partial** | Pattern-only, single-language, or relies on `--with` OSS |
| 🔴 **Gap** | No meaningful native coverage |
| ⭐ **Unique** | Venruk advantage beyond point scanners |

### What “2031 lens” means here

By 2031, Venruk’s native engine should not be “another Semgrep.” It should be:

- **Context-aware** — findings ranked by reachability, ownership, blast radius, fleet exposure
- **AI-safe** — rules for agent boundaries, prompt injection in *application code*, fail-closed tool approval
- **Logic-aware** — business invariant violations, not just syntax patterns
- **Evidence-native** — every critical finding explainable with snapshot fields (already in platform; not yet in all rules)

---

## Venruk native engine — inventory (today)

### Scanner modules (built-in)

| Scanner | Categories | Approx. native rules | Maturity |
|---|---|---:|---|
| **sast** | security | 90+ rule IDs (Python-heavy) | ✅ Python strong |
| **secrets** | secret, security | 11+ patterns + entropy | ✅ Good |
| **dependencies** | dependency, security | CVE, pin, license | 🟡 OSV-only |
| **config_audit** | configuration, security | 6 CONFIG-* rules | 🟡 Regex on configs |
| **docker** | security, configuration | 3 rules | 🟡 Basic |
| **kubernetes** | security, configuration | 3 rules | 🟡 Basic |
| **terraform** | security, configuration | 3 + 3 v2 pack | 🟡 Basic |
| **architecture** | architecture | 6 ARCH-* rules | ✅ Unique lane |
| **quality** | quality | 8 QUAL-* rules | ✅ Non-security |
| **sbom** | supply_chain | discovery only | 🟡 No findings yet |
| **external** | ingest | SARIF/Semgrep/Trivy/Gitleaks | ✅ Compose layer |

### Python SAST rule namespaces (native)

| Prefix | Domain | Count (approx.) | Example IDs |
|---|---|---:|---|
| CC-INJ-* | Injection (pattern) | 13 | SQL, cmd, path, SSRF, XXE, pickle, yaml, redirect |
| CC-TNT-* | Taint sinks | 5 | SQL, exec, file, HTTP, eval |
| CC-CRY-* | Crypto/secrets in code | 6 | Hardcoded creds, weak hash/cipher |
| CC-IMP-* | Insecure imports | 17 | Bandit B401–B413 alignment |
| CC-CFG-* | Security misconfiguration | 11 | Debug, chmod, bare except, Django |
| CC-TLS-* | TLS/SSL | 7 | verify=False, weak protocols |
| CC-WEB-* | Web/auth/template | 10 | JWT, CORS, SSTI, ReDoS, log injection |
| CC-JS-* | JavaScript AST | 8 | SQL, cmd, XSS, SSRF |
| CC-GO-*, CC-JVA-* | Go/Java beta | 2 each | Regex-only |
| CC-PY2/JS2/GO2/… | Rule pack v2 | 18 total | Cross-language pack rules |

### Benchmark posture

| Gate | Target | Result |
|---|---|---|
| OWASP Python corpus recall | ≥60% | **100%** (16/16) — GATE-A1 PASS |
| Corpus size | — | **16 samples** (small; not Semgrep-scale) |
| Taint coverage metrics | 100% on corpus | ✅ Phase 1 local taint |
| Composed mode | semgrep + trivy + gitleaks | ✅ `--with` + ingest |

**Honest limit:** 100% recall on 16 Python samples ≠ enterprise-grade SAST. It proves the harness works; it does not prove Semgrep-class breadth.

### Compose-not-replace (OSS)

```bash
venruk scan . --with semgrep,trivy,gitleaks
venruk ingest path/to/codeql.sarif
```

Venruk **must** keep this — it is the honest answer for GHAS/CodeQL parity on depth.

---

## Cursor Security Agents — taxonomy mapping

Cursor exposes **two related check taxonomies** (from dashboard screenshots). Below: each Cursor category mapped to Venruk native coverage.

### Taxonomy A — Classic appsec (6 categories)

| Cursor category | What Cursor checks | Venruk native | Venruk compose | Gap severity |
|---|---|:---:|:---:|:---:|
| **Authentication & Authorization** | Privilege escalation, IDOR, broken access control, token/session flaws | 🔴 | 🟡 (JWT/CORS rules only) | **Critical** |
| **Injection** | SQLi, cmdi, SSRF, template injection, header injection, path traversal, deserialization | ✅ | ✅ | Low (Python); Medium (JS); High (Java/Go) |
| **Logic Flaws** | Race/TOCTOU, business logic bypass, state manipulation, order-of-operations | 🔴 | 🔴 | **Critical** |
| **API Security** | Unauthenticated endpoints, mass assignment, data exposure, missing rate limits | 🔴 | 🔴 | **Critical** |
| **Cryptography & Secrets** | Hardcoded creds, weak crypto, key management, insecure storage | ✅ | ✅ | Low–Medium |
| **Infrastructure & Configuration** | IAM/RBAC, dangerous defaults, exposed services, cloud misconfig | 🟡 | 🟡 | Medium |

### Taxonomy B — Platform + AI (7 categories)

| Cursor category | What Cursor checks | Venruk native | Venruk platform (non-scan) | Gap severity |
|---|---|:---:|:---:|:---:|
| **General Security** | Auth regressions, injection, privilege escalation, secrets | 🟡 | ✅ policy + PR gate | Medium |
| **AI & Agent Trust Boundaries** | Prompt injection, unsafe tool auto-approval, model→privileged paths, fail-open infra | 🔴 | 🟡 `prompt_guard` (runtime, not SAST) | **Critical for 2031** |
| **Filesystem & Resource Access** | Path traversal, sandbox escape, symlink attacks, unvalidated paths | 🟡 | 🟡 | Medium–High |
| **Privacy & Data Handling** | Data egress, consent/privacy mode, sensitive data in logs/storage | 🔴 | 🟡 GDPR/purge (platform) | High |
| **Product & Platform Patterns** | Unauthenticated endpoints, session mutation, TLS, CSP/trusted types | 🟡 | 🟡 | Medium |
| **API & RPC Privilege** | New endpoints without access controls (**delta-focused**) | 🔴 | 🟡 PR diff possible | **Critical** |
| **Config & Template Injection** | Unsafe data in config/templates/rendering pipelines | 🟡 | 🟡 SSTI rules partial | Medium |

### Cursor vs Venruk — headline comparison

| Dimension | Cursor Security today | Venruk native scan today |
|---|---|---|
| **Detection model** | LLM agent + PR delta reasoning | Deterministic rules + local taint + OSS compose |
| **Breadth across categories** | **Wide** — explicitly covers logic, API, AI trust | **Narrow-deep** — strong injection/crypto on Python |
| **False positive control** | Agent judgment (variable) | Rule confidence + reachability ranking ⭐ |
| **Evidence / explainability** | PR comments | Finding + reachability path + workspace evidence ⭐ |
| **Fleet / multi-repo** | Per-PR | Fleet materialization + policy ⭐ |
| **AI copilot security** | **Built-in category** | Runtime guard only; **not in scan rules** |
| **Supply chain** | Not primary | OSV + Trivy compose 🟡 |
| **Languages** | Language-agnostic agent | Python ✅, JS 🟡, Java/Go 🔴 |

**Where Venruk stands vs Cursor on base scan rules:** **Behind on category breadth; ahead on intelligence layer and governance.**

Cursor is not publishing a rule catalog — it is selling **agentic PR review**. Venruk cannot match that with regex alone; Venruk **can** match it with **native logic/API/AI-trust rule programs + reachability + evidence** (next sprint opportunity).

---

## GitHub Advanced Security — mapping

| GHAS capability | What it provides | Venruk equivalent | Status |
|---|---|---|:---:|
| **Code scanning (CodeQL)** | Deep multi-language dataflow SAST | Native SAST + `--with semgrep` + SARIF ingest | 🟡 Compose |
| **Secret scanning** | Repo + push protection | `secrets` scanner + SEC-* rules | 🟡 No push protection product |
| **Dependency review** | PR diff on manifest CVEs | `dependencies` + OSV | 🟡 No rich advisory DB |
| **Dependabot** | Auto-PR bumps | Not native | 🔴 |
| **Copilot Autofix** | Suggested fixes | Gen4 copilot + remediation queue | ⭐ Different model (evidence-gated) |
| **Security advisories** | GitHub advisory DB | OSV API | 🟡 |
| **RBAC / enterprise** | Platform | SSO, RBAC, tenant RLS | ✅ (platform) |

**Venruk vs GHAS on native rules alone:** **~45%** of GHAS security *breadth*; **~85%** when composed with CodeQL/SARIF import.

**Venruk vs GHAS on unified engineering decision:** **Venruk ahead** — GHAS does not provide CTO score, fleet orchestration, architecture scanner, or cross-tool correlation in one workspace.

---

## Category deep-dive — gaps and 2031 opportunities

### 1. Authentication & authorization (🔴 → target ✅)

**Today:** CC-WEB-005/006 (JWT), CC-CFG-001 (assert-as-security). No IDOR, no missing `@login_required`, no scope checks on object access.

**Cursor has:** Full category.

**2031 target:** Rule families `CC-AUTH-*`:

- Missing auth decorator on route handlers (Flask/FastAPI/Django patterns)
- IDOR pattern: user input flows to object lookup without tenant check
- Broken access control: admin routes without role guard
- Session fixation / insecure cookie flags (pattern)

**Realistic sprint scope:** 8–12 Python rules + 4 JS rules + corpus samples.

---

### 2. Logic flaws (🔴 → target 🟡)

**Today:** TOCTOU mentioned only in `mktemp()` rule narrative — **no race, no business logic rules**.

**Cursor has:** Dedicated category (race, TOCTOU, state manipulation).

**2031 target:** This is hard natively. Options:

| Approach | Effort | Honesty |
|---|---|---|
| Pattern rules for obvious races (file temp, double-check) | Medium | 🟡 Partial |
| Semgrep/CodeQL compose for depth | Low | ✅ Honest |
| Symbolic / IR-based analysis | Very high | Not next sprint |
| **AI-augmented logic review** (Gen4 on diff + invariant hints) | Medium | ⭐ Venruk moat |

**Recommendation:** Don’t pretend regex solves TOCTOU. Ship **“logic flaw hints”** via intelligence layer + optional Semgrep pack; add **5–8 high-confidence pattern rules** only.

---

### 3. API security (🔴 → target 🟡)

**Today:** No mass assignment, rate limiting, or OpenAPI exposure rules.

**2031 target:** Rule families `CC-API-*`:

- FastAPI/Flask: `@app.route` without auth on mutating methods
- Mass assignment: `**request.json` into ORM/model constructors
- Missing rate limit decorator on sensitive endpoints (pattern)
- Excessive response: serializing full ORM objects with sensitive fields

**Delta-focused PR scanning** (like Cursor): compare OpenAPI/route table diff vs auth middleware — **Venruk PR gate could add this without new AST engine**.

---

### 4. AI & agent trust boundaries (🔴 scan / 🟡 runtime → target ⭐)

**Today:**

- Runtime: `copilot/security/prompt_guard.py`, P6-11 injection retest ✅
- Scan rules: **none** for prompt injection in app code, unsafe tool approval, MCP over-permission

**Cursor has:** Dedicated category — **this is 2031-critical for Venruk**.

**2031 target:** Rule families `CC-AI-*`:

- User/model content passed to `subprocess`, `eval`, SQL without sanitization (**bridge to injection**)
- MCP tool definitions without approval gate
- `auto_approve=True` or equivalent patterns
- LLM output rendered without EvidenceBadge path (platform lint, not traditional SAST)
- Fail-open: `except: pass` around agent tool execution

**Unique Venruk angle:** First scanner that treats **agent boundaries as first-class SAST category** — Cursor does it in agent; Venruk can do it in **deterministic rules + platform gates**.

---

### 5. Injection (✅ Python → extend 🟡)

**Strong today:** CC-INJ-001…013, CC-TNT-001…005, OWASP corpus PASS.

**Gaps vs Cursor list:**

| Sub-type | Venruk | Notes |
|---|---|:---:|
| SQL injection | ✅ | Taint Phase 1 |
| Command injection | ✅ | |
| SSRF | ✅ | |
| Path traversal | ✅ | |
| Template injection (SSTI) | 🟡 | CC-WEB-002 Jinja; header injection **missing** |
| Unsafe deserialization | ✅ | pickle/yaml |
| **Header injection** | 🔴 | Add CC-INJ-014 |
| **HTTP request splitting** | 🔴 | Low priority |

**JS/TS:** 8 rules vs Semgrep’s hundreds — **compose for depth**.

---

### 6. Cryptography & secrets (✅ → maintain)

**Strong:** CC-CRY-*, SEC-*, CC-TLS-*, secrets entropy.

**Gaps:**

- No **live secret verification** (GitHub push protection style) — product feature, not scan rule
- Weak **key rotation / KMS usage** patterns — add CC-CRY-007…010
- **.env committed** — partially CONFIG-*; strengthen

---

### 7. Infrastructure & configuration (🟡 → target ✅)

**Today:** DOCKER-*, K8S-*, IAC-TF-*, CONFIG-*, CC-CFG-*.

**Gaps vs Cursor:**

- IAM overly permissive — only TF-001 security group pattern
- Exposed internal services — **missing**
- K8s: only 3 rules (need NetworkPolicy, hostPath, service account automount)
- **CSP / Trusted Types** — CC-WEB partial; no CSP header rules

**2031 target:** Expand IaC to **15+ rules per provider** or document **Trivy compose as required** for cloud depth.

---

### 8. Privacy & data handling (🔴 scan → 🟡 platform)

**Today:** GDPR purge, fleet privacy audit, conversation grounding — **platform**, not SAST.

**Cursor category:** Unauthorized egress, consent checks, PII in logs.

**2031 target:** Rule families `CC-PRV-*`:

- PII patterns in log statements (extend CC-WEB-010)
- Analytics/track calls with raw email/phone literals
- Missing redaction before export endpoints

---

## Where Venruk already beats Cursor & GHAS (keep investing)

| Capability | Why it matters in 2031 |
|---|---|
| **Reachability-ranked findings** | “Critical” only matters if exploitable — giants under-rank this in PR UX |
| **Cross-scanner deduplication** | One finding entity from Semgrep + native + CodeQL |
| **Architecture + tech-debt scanner** | Neither Cursor nor GHAS owns structural debt |
| **Fleet-scale orchestration** | 2000-repo proof — security at org scale, not single PR |
| **Policy engine + natural language policy** | Org-wide gates beyond PR comment |
| **Evidence-native AI** | EvidenceBadge, snapshot-grounded copilot — Cursor agent lacks Venruk trust model |
| **Compose-not-replace** | Honest enterprise story; avoids rebuilding CodeQL |
| **Compliance mapping** | SOC2/ISO rule→control mapping built-in |

**Strategic rule:** Improve native engine **where it strengthens the moat**, compose **where giants already won**.

---

## Recommended next-sprint themes (advisory — not implementation)

Priority order for a **Native Engine Strengthening** sprint series:

### Sprint NE-1 — Cursor parity pack (Python + JS)

**Goal:** Close obvious Taxonomy A gaps without pretending to be CodeQL.

| Deliverable | Rules (target) | Category |
|---|---|---|
| Auth/IDOR starter pack | 8–10 `CC-AUTH-*` | Authentication & Authorization |
| API security starter | 6–8 `CC-API-*` | API Security |
| Header injection + log PII | 2–4 `CC-INJ-*`, `CC-PRV-*` | Injection, Privacy |
| OWASP corpus expansion | 16 → **40** samples | Benchmark honesty |

**Exit:** Cursor Taxonomy A categories move from 🔴 to 🟡 on Python.

### Sprint NE-2 — AI & agent trust (2031 differentiator)

**Goal:** First native **CC-AI-*** rule family + scan-time checks for MCP/tool approval patterns.

| Deliverable | Notes |
|---|---|
| `CC-AI-001…008` | Prompt→privileged sink, auto-approve, fail-open tool handlers |
| Bridge to `prompt_guard` | Scan findings → runtime guard expectations |
| Corpus | Agent-vulnerable samples in `tests/benchmark/scanner/` |

**Exit:** Cursor Taxonomy B “AI & Agent Trust” moves from 🔴 to 🟡 native + ⭐ platform.

### Sprint NE-3 — Logic & API delta gates

**Goal:** PR **delta-focused** security (Cursor’s API/RPC privilege model).

| Deliverable | Notes |
|---|---|
| New route detector | Diff OpenAPI / Flask routes vs auth middleware |
| “New endpoint without auth” gate | CI fail on PR |
| Logic flaw hints | Intelligence layer flags; 5 pattern rules max |

**Exit:** API & RPC Privilege 🟡 → ✅ for Python web stacks.

### Sprint NE-4 — Language depth honesty

**Goal:** Don't fake Java/Go depth — ship compose packs.

| Deliverable | Notes |
|---|---|
| `--with codeql` template | SARIF ingest CI template |
| Java/Go: 5 high-value rules each | Or document “compose required” |
| SCANNER_DEPTH_SCORECARD v2 | Published recall per language |

---

## Benchmark & quality bar (2031 standard)

| Metric | Today | 2031 target |
|---|---|---|
| OWASP Python corpus size | 16 | **100+** |
| Native recall (Python) | 100% of 16 | **≥90% of 100** |
| False positive rate (panel) | Not published | **≤15%** on pilot repos |
| JS/TS native recall | Unmeasured | **≥60%** or “compose required” badge |
| Category coverage vs Cursor Taxonomy A | **2/6 Strong, 4/6 Gap** | **5/6 Strong or Partial** |
| Time-to-scan (large monorepo) | <5 min (P6-2) | Maintain |
| Reachability attach rate on CRITICAL | GA-3A capped | **≥80%** complete analysis badge |

---

## SpaceX-grade aspiration (honest note)

Public information about high-assurance engineering at companies like SpaceX is limited. Industry best practice combines:

- **Multiple engines** (CodeQL, custom linters, formal methods on critical paths)
- **Mandatory code review** with domain experts
- **Supply chain controls** beyond OSV
- **Runtime verification** and hardware-in-the-loop tests

Venruk’s honest path to “better than existing tools” for sophisticated buyers:

1. **Never claim single-engine superiority** — claim **superior decision quality**
2. **Native rules where differentiation matters** (AI trust, reachability, fleet policy)
3. **Compose for depth** (CodeQL, Semgrep Pro, Trivy)
4. **Publish reproducible benchmarks** — trust is earned with artifacts, not slogans

---

## Appendix A — Venruk rule ID quick reference

See `src/venruk/scanners/sast/` and `docs/enterprise/GATE_A1_SCANNER_REPORT.md` for full lists.

**Security-relevant prefixes:** CC-INJ, CC-TNT, CC-CRY, CC-IMP, CC-CFG, CC-TLS, CC-WEB, CC-JS, SEC-, CONFIG-, DEP-, DOCKER-, K8S-, IAC-TF-

**Rule pack taxonomy (`RuleCategory`):** injection, crypto, secrets, iac, supply_chain, config, quality, web

---

## Appendix B — Cursor built-in checks (verbatim categories)

**Set 1:** Authentication & Authorization · Injection · Logic Flaws · API Security · Cryptography & Secrets · Infrastructure & Configuration

**Set 2:** General Security · AI & Agent Trust Boundaries · Filesystem & Resource Access · Privacy & Data Handling · Product & Platform Patterns · API & RPC Privilege · Config & Template Injection

---

## Appendix C — related internal docs

| Document | Path |
|---|---|
| Compose not replace | `docs/enterprise/sales/COMPOSE_NOT_REPLACE.md` |
| GATE-A1 report | `docs/enterprise/GATE_A1_SCANNER_REPORT.md` |
| Scanner depth scorecard | `docs/enterprise/SCANNER_DEPTH_SCORECARD.md` |
| Scanner comparison | `docs/enterprise/benchmarks/SCANNER_COMPARISON.md` |
| Product assessment | `docs/vision/VENRUK_PRODUCT_ASSESSMENT_2026-07.md` |
| Competitive matrix | `docs/vision/IMPORTANT_COMPARISON_WITH_EXISTING_TOOLS.md` |
| ADR-010 baseline first | `docs/adr/ADR-010-scanner-baseline-first.md` |
| ADR-011 OSS hub | `docs/adr/ADR-011-oss-integration-hub.md` |
| Security standard (AI threats) | `docs/standards/trust/SECURITY_STANDARD.md` |

---

## Decision summary for sprint author

| Question | Answer |
|---|---|
| Can Venruk match Cursor on PR security categories today? | **No** — gaps in logic, API, auth/IDOR, AI trust scan rules |
| Can Venruk match GHAS CodeQL depth natively? | **No** — use compose + SARIF |
| Should Venruk try anyway? | **Selectively** — AI trust + API delta + auth starter packs |
| What makes a *better product* in 2031? | Reachability + evidence + fleet policy + AI-safe scanning — not 10,000 regex rules |
| Recommended next sprint name | **NE-1: Cursor Parity Pack (Auth + API + Corpus)** |

**Implementation plan:** [NATIVE_ENGINE_SPRINT_PLAN.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_SPRINT_PLAN.md) (NE-1 … NE-8, 16 weeks to launch)

**Market benchmark (SonarQube lens):** [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md) — Venruk Now vs NE-8 vs SonarQube, GHAS, Semgrep, Veracode, Checkmarx, Snyk

*End of report — saved for next sprint planning. No implementation included.*

---

## Appendix — SonarQube competitive field (Venruk Now vs NE-8)

SonarSource publishes six comparison matrices positioning SonarQube ahead of GHAS, Semgrep, Veracode, Checkmarx, and Snyk. Extended analysis with Venruk columns lives in [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md).

| Competitor | Venruk Now | Venruk NE-8 | Venruk wedge |
|---|---|---|---|
| SonarQube | 🟡 native 5.8; ⭐ product 7.9 | ⭐ platform superset | AI-trust SAST + delta gate + GATE-NE1 |
| GHAS | 🟡 CodeQL depth | ⭐ all rows | Multi-SCM + correlation + no lock-in |
| Semgrep | ⭐ intelligence | ⭐ all rows | Not a pattern linter |
| Veracode | ⭐ source workflow | ⭐ all rows | PR gates without binary upload |
| Checkmarx | ⭐ native correlation | ⭐ all rows | vs Fusion post-process |
| Snyk | ⭐ quality+architecture | ⭐ all rows | Unified gate beyond security-only |

**NE sprint mapping for Sonar-gap rows:** NE-2 auth · NE-3 API+delta · NE-4 AI-trust · NE-5 privacy+logic · NE-6 infra · NE-7 benchmark · NE-8 competitive RC

**Market benchmark (SonarQube lens):** [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md)

**AI review competitors:** [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md)
