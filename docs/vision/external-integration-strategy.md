# CodeCTO — External Scanner Integration Strategy
## Honest Engineering Decision Record

> **Purpose:** This document captures the architectural decision on how CodeCTO integrates with external OSS security tools (Trivy, Semgrep, Gitleaks, Checkov, etc.), the rationale for the chosen approach, and the roadmap for improving the native detection engine. It is an engineering decision record, not a marketing document.

**Date:** June 2026  
**Status:** Active — guiding V1.1 → V2

---

## The Question

CodeCTO can integrate with external OSS security tools in three ways. Which approach is correct?

---

## The Three Options

| | Option 1: User runs it, CodeCTO ingests | Option 2: CodeCTO runs it for the user | Option 3: Fork and modify |
|---|---|---|---|
| **You own the code?** | No | No | Yes |
| **Maintenance burden** | Near zero | Medium | Very high |
| **User experience** | Some friction (user must install tool) | Seamless | Seamless |
| **Risk if tool changes** | Low — they update format, you update parser | Medium — their CLI breaks, your wrapper breaks | None — you control it |
| **Legal risk** | None | None | Depends on license |
| **Time to ship** | Already done | 1–2 weeks per tool | 3–6 months per tool |
| **Enterprise appeal** | Good (they already have the tool) | Very good (one command) | Irrelevant if native is better |

---

## Decision: Do Option 1 now. Do Option 2 next. Never do Option 3.

---

## Option 1 — Already Built. Keep It.

**What it is:** The user runs an external tool and feeds the output to CodeCTO.

```bash
# Step 1: user runs Trivy themselves (they often already do this in CI)
trivy fs --format json --output trivy-results.json .

# Step 2: user feeds it to CodeCTO
codecto ingest trivy-results.json

# Step 3: next scan picks it up automatically
codecto scan .
```

**What is already built:**
- `codecto ingest <file>` command — copies the file into `.codecto-reports/`
- `ExternalScannerPlugin` — scans `.codecto-reports/` every scan, auto-detects format
- Parsers for Trivy JSON, Semgrep JSON, and generic SARIF — all working today

**Why keep it:**
- Zero maintenance cost
- Ideal for enterprises that already run Trivy or Semgrep in their CI pipelines
- They do not need CodeCTO to run a tool they already have and trust
- Their existing tool investments get CodeCTO's intelligence layer on top at no extra cost

**Do not replace this. It is the correct answer for a large segment of enterprise users.**

---

## Option 2 — Build This Next. High Value, Low Complexity.

**What it is:** CodeCTO checks if a tool is installed, runs it invisibly, and ingests the output — all as part of `codecto scan .`

```bash
# Option 1 (today) — user does two steps
trivy fs --format json --output trivy.json .
codecto ingest trivy.json

# Option 2 (future) — user does one step
codecto scan . --with trivy
# CodeCTO: checks if trivy is installed, runs it, ingests output, proceeds
```

**Why this matters:** The most common enterprise adoption blocker is setup friction. If a developer has to install Trivy separately, configure it, run it, and then feed the output to CodeCTO — half of them will not do it. If CodeCTO runs it invisibly as part of `codecto scan .`, they get full value on first use.

**How hard is it:** Very easy. The detection code already exists. Each runner is ~30 lines:

```python
class TrivyRunner:
    def is_available(self) -> bool:
        return shutil.which("trivy") is not None
    
    def run(self, path: Path) -> Path:
        output = path / ".codecto-reports" / "trivy-auto.json"
        subprocess.run(
            ["trivy", "fs", "--format", "json", "--output", str(output), str(path)],
            check=True,
            capture_output=True,
        )
        return output
```

Then in `ScannerStage`, before the main scan loop:

```python
if config.trivy_enabled and TrivyRunner().is_available():
    TrivyRunner().run(root_path)
# ExternalScannerPlugin already picks it up from .codecto-reports/ — no other changes needed
```

The rest of the pipeline — correlation, graph, reachability, ownership, risk attribution — already handles these findings identically to native findings. **No additional work required.**

**Suggested rollout order:**
1. Trivy — most common in cloud-native environments
2. Semgrep OSS — every security-focused team already runs it
3. Gitleaks — standard for secrets in enterprise CI

---

## Option 3 — Do Not Do This.

**What it is:** Forking the OSS tool's repository, modifying it, and shipping the modified version as part of CodeCTO.

**Why this is a trap:**

### Maintenance debt is brutal
Trivy releases new versions constantly — every release includes CVE database updates, new scanner features, and bug fixes. If you fork, you must either:
- Merge their changes forever (you become an unpaid maintainer of their codebase), or
- Fall behind and ship stale CVE data, which is worse than not scanning at all

### License risk is real
- Trivy: Apache 2.0 — technically safe to fork
- Semgrep: mixed license — OSS rules are LGPL, the engine has commercial restrictions
- Checkov: Apache 2.0 — safe, but verify
- The moment you fork and distribute modified code, you take on compliance obligations. A lawyer must review each tool before forking.

### You get nothing from it
If you fork Trivy and spend 3 months integrating it deeply into CodeCTO, you still have Trivy's detection quality. Aqua Security (Trivy's maintainer), with a dedicated team, will always improve it faster than you can. You have gained nothing in detection quality and lost 3 months that could have gone into reachability, attack paths, or the fix agent — which is where your actual differentiation lives.

### The one narrow exception
If you need to port **rules** (not the engine) into CodeCTO's native format, that is legitimate. For example:
- Semgrep's public rule registry is licensed for study and adaptation
- You can read a Semgrep rule, understand the vulnerability pattern, and write the equivalent in CodeCTO's AST rule format

This is borrowing ideas, not forking code. The distinction matters legally and operationally.

---

## The Strategic Logic

```
Your moat is NOT detection.
  Anyone can run Trivy.
  Anyone can run Semgrep.
  These tools are free and well-maintained.

Your moat IS what happens after detection:
  → Reachability (can an attacker actually reach this?)
  → Attack paths (how would they traverse the system?)
  → Ownership resolution (who is accountable?)
  → Risk attribution (what is the blast radius?)
  → The knowledge graph (what is connected to what?)
  → The AI copilot (explain it in natural language)
  → The autonomous fix agent (fix it automatically)

Every hour spent on Option 3 (forking detection tools)
is an hour NOT spent on the intelligence layers.

Correct engineering investment priority:
  70% → intelligence layers (graph, reachability, copilot, fix agent)
  20% → native detection quality (benchmark and improve your own scanners)
  10% → Option 2 adapters (reduce adoption friction)
   0% → Option 3 (forking)
```

---

## How the Full Pipeline Works With Option 2

When `codecto scan . --with trivy --with semgrep` runs, this is the exact execution flow:

```
codecto scan . --with trivy --with semgrep
                    ↓
         DiscoveryStage
         (file discovery, change detection, cache lookup)
                    ↓
         ScannerStage  ← THIS IS WHERE EVERYTHING HAPPENS
         ┌─────────────────────────────────────────────────────┐
         │                                                     │
         │  Option 2 runners (sequential, pre-scan):           │
         │    TrivyRunner.run()   → .codecto-reports/trivy.json│
         │    SemgrepRunner.run() → .codecto-reports/semgrep.json│
         │                                                     │
         │  Native engines (parallel threads):                 │
         │    Thread 1: SASTScanner.scan()                     │
         │    Thread 2: SecretsScanner.scan()                  │
         │    Thread 3: DependencyScanner.scan()               │
         │    Thread 4: ArchitectureScanner.scan()             │
         │    Thread 5: DockerScanner.scan()                   │
         │    Thread 6: KubernetesScanner.scan()               │
         │    Thread 7: TerraformScanner.scan()                │
         │    ...                                              │
         │    Thread N: ExternalScannerPlugin.scan()           │
         │              reads .codecto-reports/                │
         │              returns Finding objects with           │
         │              scanner="external-trivy" etc.          │
         │                                                     │
         └─────────────────────────────────────────────────────┘
                    ↓
         All findings combined into one list
         [Finding(scanner="sast"), Finding(scanner="external-trivy"), ...]
                    ↓
         CorrelationStage
         Deduplication: if DependencyScanner AND Trivy both found CVE-2024-1234
         → they are merged into ONE finding with evidence from both sources
                    ↓
         GraphStage
         (knowledge graph built from all findings, regardless of origin)
                    ↓
         EnrichmentStage
         (ownership resolved for ALL findings — Trivy CVEs get owners too)
                    ↓
         RiskStage
         (reachability + attack paths for ALL findings)
                    ↓
         ScanResult
         ┌─────────────────────────────────────────────────┐
         │  Native SAST findings + attack paths + owner    │
         │  Native secrets findings + owner                 │
         │  Trivy CVEs + reachability + owner + blast radius│
         │  Semgrep findings + attack paths + owner        │
         │  All with the same intelligence layer on top    │
         └─────────────────────────────────────────────────┘
```

**The critical point: the native engine is not replaced.** Option 2 adds external runners as a pre-step. Native scanners still run in parallel. `ExternalScannerPlugin` is just another plugin in the same stage. There is no conflict.

---

## The Native Engine: Current State and Improvement Roadmap

Understanding where the native engine stands today is essential before deciding what to build next.

### Current SAST Engine State

The SAST scanner currently has:
- **Parser:** Python AST (`PythonAstParser`) and partial JavaScript (`TreeSitterParser`)
- **Rules:** 3 active rules — SQL injection, command injection, hardcoded credentials
- **Languages:** Python (solid), JavaScript (partial)

The Secrets scanner is more mature: entropy analysis + regex pattern library + git history scanning, which is competitive with Gitleaks for most use cases.

Architecture, configuration, IaC, Kubernetes, and Docker scanners have their own rule sets and are native-only with no external equivalent.

### Improvement Step 1 — More Rules, Same Engine (Easiest, Highest ROI)

The AST parser and rule execution framework are already built. Adding rules costs very little — each new rule is typically 30–80 lines of Python. No new infrastructure required.

**High-value OWASP Top 10 rules to add:**

| Rule | Class | Detectable without taint? |
|---|---|---|
| SQL Injection (extended patterns) | A03 Injection | Partially — common patterns yes |
| Command Injection (extended) | A03 Injection | Partially |
| Path Traversal | A01 Broken Access Control | Yes — pattern match |
| SSRF (Server-Side Request Forgery) | A10 SSRF | Yes — pattern match |
| Insecure Deserialization | A08 | Yes — `pickle.loads`, `yaml.load` |
| XXE (XML External Entity) | A05 | Yes — `xml.etree` patterns |
| Open Redirect | A01 | Yes — `redirect(user_input)` |
| Weak Cryptography | A02 Crypto | Yes — MD5, SHA1, DES usage |

These are pattern-matchable at the AST level without taint tracking, and cover the majority of real-world findings from Bandit and basic Semgrep.

### Improvement Step 2 — Detection Benchmark Suite

**You cannot improve what you cannot measure.**

Build a suite of intentionally vulnerable sample files (public datasets exist: SARD, Juliet Test Suite, OWASP WebGoat Python port):

```bash
codecto scan ./tests/benchmark/vulnerable_samples/ --module sast
# Target output:
# Expected: 47 known vulnerabilities
# Found:    12
# Precision: 100% (no false positives)
# Recall:    25%  (missing 35 — this tells you exactly what to build next)
```

This converts "improve detection quality" from a vague goal into a sprint-trackable metric. Recall goes from 25% → 40% → 60% → 80% with each rule addition. You see exactly what you are missing and build that rule next.

**This benchmark suite is as important as the rules themselves.** Without it, you have no evidence-based answer to "is CodeCTO SAST better than Bandit?" With it, you do.

### Improvement Step 3 — Taint Tracking Phase 1 (Local, Single-Function)

This is the single largest jump in SAST detection quality. It catches the entire class of injection vulnerabilities that pattern matching misses — where the vulnerable pattern is not directly visible at the call site because it flows through intermediate variables.

**What pattern matching misses:**
```python
def process(user_id):
    # Pattern matching looks for db.execute("..." + something)
    # It does not see this:
    query = "SELECT * FROM users WHERE id = " + user_id
    result = db.execute(query)   # ← pattern matching misses this (query looks like a variable)
```

**What taint tracking catches:**
```python
def process(user_id):           # ← taint SOURCE: function parameter
    query = "SELECT * FROM users WHERE id = " + user_id  # ← taint PROPAGATES
    result = db.execute(query)  # ← taint SINK: FINDING emitted
```

**Why CodeCTO is well-positioned for this:** The call graph (`GraphStage`, `PythonGraphBuilder`) already knows which function calls which. Taint tracking is essentially "walk the call graph carrying a taint set." The hardest prerequisite is already built.

**Phased approach:**

| Phase | Scope | Difficulty | Catch rate boost |
|---|---|---|---|
| T1 | Local taint within one function | Medium — 4–6 weeks | +30–40% recall |
| T2 | Interprocedural (across function calls) | Hard — 2–3 months | +20–30% additional |
| T3 | Library summaries and sanitizer modeling | Ongoing — multi-year | +10–20% additional |

Phase T1 alone would make CodeCTO SAST competitive with Bandit and close the gap with basic Semgrep for the most common injection vulnerability classes.

### Improvement Step 4 — Multi-Language Expansion

The `TreeSitterParser` already exists in the codebase and tree-sitter supports 40+ languages. The infrastructure is there. What is missing is language-specific rule files.

```
src/codecto/scanners/sast/rules/
    injection.py        ← Python (exists)
    hardcoded.py        ← Python (exists)
    injection_js.py     ← needs building (high priority — JavaScript is everywhere)
    injection_java.py   ← needs building (high priority — enterprise Java codebases)
    injection_go.py     ← needs building (medium priority — growing adoption)
    injection_ts.py     ← needs building (TypeScript — derived from JS rules)
```

JavaScript and TypeScript rules are the highest-priority expansion because they cover the widest range of web application codebases where injection vulnerabilities are most prevalent.

---

## Where the Native Engine Stays Permanently Superior

Even after Option 2 is fully built and Trivy and Semgrep run automatically, the native engine does things no external tool can do:

| Capability | Native Engine | Trivy | Semgrep |
|---|---|---|---|
| CVE detection | ★★★ | ★★★★★ | ✗ |
| SAST injection detection | ★★★ (improving) | ✗ | ★★★★★ |
| Architecture anti-patterns | ★★★★ | ✗ | ✗ |
| Tech debt scoring & prediction | ★★★★ | ✗ | ✗ |
| Config audit | ★★★ | ★★★ | ✗ |
| Kubernetes security | ★★★ | ★★★★ | ✗ |
| IaC security | ★★★ | ★★★★ | ✗ |
| **Feeds directly into graph** | ✓ Native | ✓ Via bridge | ✓ Via bridge |
| **Reachability-aware** | ✓ | ✓ Via CodeCTO | ✓ Via CodeCTO |
| **Ownership-aware** | ✓ | ✓ Via CodeCTO | ✓ Via CodeCTO |
| **Attack path context** | ✓ | ✓ Via CodeCTO | ✓ Via CodeCTO |

**Architecture, tech debt, and config scanning have no external equivalent. These are permanently native-only capabilities.** No external tool produces an architecture coupling report or a god class analysis or a chokepoint risk score. These are CodeCTO's exclusive detection domain.

---

## Summary

```
Detection strategy in one diagram:

Native engine:         ████████░░  (improves every sprint: more rules → taint → multi-language)
External via Option 1: ████████░░  (already built, enterprises with existing tools)
External via Option 2: ░░░░░░░░░░  (build next, seamless adoption for new users)
Option 3 (forking):    ✗✗✗✗✗✗✗✗✗✗ (do not do this)

Intelligence layer:    ████████████  (same for ALL findings regardless of origin)
                                     ↑
                       This is CodeCTO's permanent competitive moat.
                       No external tool can replicate it.
```

**Decision summary:**
- **Option 1:** Keep it. Already done. Zero cost.
- **Option 2:** Build it next. Trivy first, then Semgrep, then Gitleaks. ~30 lines per runner.
- **Option 3:** Never. The maintenance debt, license risk, and opportunity cost make it the wrong investment at any stage.
- **Native engine:** Improve continuously. Add OWASP Top 10 rules, build a benchmark suite, implement taint tracking in phases, expand to JavaScript/Java.

---

*This document is a living engineering decision record. Update it when the integration strategy changes or when a new external tool is added.*
