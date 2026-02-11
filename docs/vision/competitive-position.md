# CodeCTO — Current State vs. Competitive Landscape
## Where We Stand: Honest Assessment

> **Purpose:** This document measures CodeCTO's current implementation against the 14-layer vision and compares our position against the competitive landscape. It is a navigation instrument, not a marketing document. Every claim is grounded in what is actually built and shipped as of June 2026.

**Date:** June 2026  
**Test Suite:** 2,722 passing, 0 failures  
**Version:** V1.0 (pre-RC1)

---

## Part 1 — Vision Completion by Layer

### Overall Progress

```
Layer 1   Detection Platform          ████████░░  75%  Shipped (partial)
Layer 2   Correlation Engine          ██████████  95%  Shipped
Layer 3   Knowledge Graph             ████████░░  80%  Shipped
Layer 4   Reachability Intelligence   ███████░░░  70%  Shipped
Layer 5   Attack Path Intelligence    ██████░░░░  60%  Shipped (basic)
Layer 6   Ownership Intelligence      █████████░  85%  Shipped
Layer 7   Risk Attribution            ████████░░  75%  Shipped (dual engine)
Layer 8   Architecture Intelligence   █████░░░░░  50%  Shipped (basic)
Layer 9   Organizational Intelligence ██░░░░░░░░  20%  Prototype
Layer 10  Predictive Intelligence     █░░░░░░░░░  10%  Foundation only
Layer 11  Executive Intelligence      ░░░░░░░░░░   0%  Not started
Layer 12  Engineering Copilot         ████░░░░░░  40%  Prototype
Layer 13  Autonomous Fix Agent        ███░░░░░░░  30%  Prototype
Layer 14  Engineering Memory          ██░░░░░░░░  15%  Foundation only
```

---

### Layer 1 — Detection Platform: 75%

**What is built:**

| Scanner | Status | Native? | Notes |
|---|---|---|---|
| `SecretsScanner` | ✅ Shipped | ✓ Native | Regex + entropy, live verification |
| `SASTScanner` | ✅ Shipped | ✓ Native | Python AST-based rules |
| `QualityScanner` | ✅ Shipped | ✓ Native | Dead code, complexity |
| `DependencyScanner` | ✅ Shipped | ✓ Native | CVE lookup, GHSA |
| `ArchitectureScanner` | ✅ Shipped | ✓ Native | Anti-pattern detection |
| `ConfigurationScanner` | ✅ Shipped | ✓ Native | Misconfig detection |
| `ConfigAuditScanner` | ✅ Shipped | ✓ Native | Hardening checks |
| `DockerScanner` | ✅ Shipped | ✓ Native | Dockerfile security |
| `KubernetesScanner` | ✅ Shipped | ✓ Native | K8s manifests |
| `TerraformScanner` | ✅ Shipped | ✓ Native | IaC security |
| `ExternalScannerPlugin` | ✅ Shipped | Bridge | Plugin interface for external tools |
| API Security Scanner | ❌ Not built | — | V2 item |
| AI Security Scanner | ❌ Not built | — | V2 item |
| Cloud Security Scanner | ❌ Not built | — | V2 item |
| License Compliance | ❌ Not built | — | V2 item |

**Gap:** Multi-language SAST beyond Python. External integrations (Semgrep, Trivy, Checkov) are supported via `ExternalScannerPlugin` but there are no pre-built adapters yet.

**Benchmarks done:** None yet. Vision requires continuous benchmarking vs. Semgrep, CodeQL, Gitleaks, Trivy.

---

### Layer 2 — Correlation Engine: 95%

**What is built:**
- `CorrelationEngine` + `CorrelationStage` — fully operational
- Fingerprint-based deduplication
- Ignore rule application (`.codecto-ignore`)
- Root-cause grouping
- Evidence merging from multiple scanners
- Correlation statistics surfaced in `ScanResult.metadata`

**Gap:** Cross-repo correlation (enterprise-scale deduplication across repositories) is not yet implemented.

---

### Layer 3 — Knowledge Graph: 80%

**What is built:**
- `KnowledgeGraph` — full node/edge model with typed entities
- `PythonGraphBuilder` — AST-based call graph construction (fully implemented, C2.8 complete)
- `GraphStage` — pipeline integration
- `CallSiteCollector` — call-site resolution with collision-safe canonical IDs
- Graph validation, determinism guarantees
- `GraphIdResolver` — collision-safe ID generation

**Gap:**
- JavaScript/TypeScript graph construction not yet built (Python only)
- No cross-service graph federation
- No runtime call graph (static analysis only)

---

### Layer 4 — Reachability Intelligence: 70%

**What is built:**
- `ReachabilityAnalyzer` — full C3.2 verdicts (REACHABLE/UNREACHABLE/UNKNOWN)
- `EntrypointDetector` — HTTP, CLI, message consumer detection
- Evidence-backed verdicts with call path tracing
- `ReachabilityReport` with per-finding metadata
- P1.1a write-back: every finding carries `metadata["reachability"]`
- Full SARIF export with reachability context

**Gap:**
- Python-only (no JS/TS reachability)
- Runtime tracing not yet supported
- Reachability across service boundaries not yet modeled

---

### Layer 5 — Attack Path Intelligence: 60%

**What is built:**
- `AttackPathBuilder` — constructs ordered attack paths from entrypoints to vulnerable nodes
- Path scoring and sorting
- `AttackSimulationEngine` — blast radius simulation
- `codecto attack-path` CLI command
- Attack path summary in `ScanResult.metadata["reachability"]`

**Gap:**
- Trust boundary modeling is limited
- Multi-service attack chains not yet supported
- Path visualization (UI) is not built

---

### Layer 6 — Ownership Intelligence: 85%

**What is built:**
- `OwnershipEngine` — full 5-tier resolution (CODEOWNERS, Service Metadata, Git History, Git Blame, Fallback)
- P0.6a memoization (eliminates redundant git subprocesses)
- P0.6b delta-only enrichment
- `OwnershipGraphBuilder` — TEAM/OWNER nodes, OWNS/RESPONSIBLE_FOR edges
- `codecto owner` CLI command
- Ownership summary in `ScanResult.metadata["ownership"]`

**Gap:**
- Team Metadata tier (Tier 3) is a placeholder — no org directory API integration yet
- Multi-repo ownership federation
- Ownership trend tracking over time

---

### Layer 7 — Risk Attribution: 75%

**What is built:**
- Legacy `RiskAttributionEngine.calculate_risk()` — O(N) per-owner scoring over all findings
- D2 `RiskAttributionEngine.calculate_risk_report()` — reachability-weighted scoring
- `RiskAttributionReport` with `OwnerRiskSummary` per owner
- `metadata["risk_attribution"]` and `metadata["risk_attribution_v2"]` both in `ScanResult`
- `findings_scope` tag for transparency about population differences
- `codecto owner` consumes risk attribution

**Gap:**
- Dual-engine architecture (legacy + D2) is a known technical debt (S7)
- Business criticality weighting not yet implemented
- No blast-radius-to-revenue mapping

---

### Layer 8 — Architecture Intelligence: 50%

**What is built:**
- `ArchitectureScanner` — anti-pattern detection
- `TechDebtPredictor` — god class detection, chokepoint analysis, coupling metrics
- `codecto tech-debt` CLI command
- Tech-debt findings appended to scan results

**Gap:**
- AI architecture review (`--ai-arch`) has a known B3 scoring inconsistency (V1.1)
- No architectural trend tracking over time
- No cross-team architectural health comparison
- No monolith formation detection

---

### Layer 9 — Organizational Intelligence: 20%

**What is built:**
- Per-owner risk scores visible in `metadata["risk_attribution"]`
- `codecto owner` shows which team owns what
- Dashboard has per-finding ownership visibility

**Gap:** No team-level trend tracking, no ownership gap alerting, no velocity metrics, no organizational benchmark.

---

### Layer 10 — Predictive Intelligence: 10%

**What is built:**
- `TechDebtPredictor` foundation provides decay signals
- Stage timing in `metadata["pipeline"]` provides performance baselines

**Gap:** No time-series trend analysis, no forecasting model, no "if nothing changes, this is where you'll be in 90 days" output.

---

### Layer 11 — Executive Intelligence: 0%

**What is built:** Nothing yet.

**Gap:** Business impact mapping, compliance posture scoring, board-level reporting, revenue-risk correlation — all V2/V3 items.

---

### Layer 12 — Engineering Copilot: 40%

**What is built:**
- `CopilotContextBuilder` — full graph-backed context assembly
- `codecto copilot` CLI interactive mode
- AI provider support: DeepSeek, GLM-5.2, Local fallback
- Graph-context-injected queries

**Gap:**
- Copilot answers are not yet fully evidence-cited (still partially LLM inference)
- No session memory / follow-up context
- No structured output format for downstream consumption

---

### Layer 13 — Autonomous Fix Agent: 30%

**What is built:**
- `FixAgentBuilder` — fix generation framework (865 lines)
- `FixEngine` — auto-fix orchestration
- `FixValidator` — correctness validation
- `ValidationPipeline` — multi-step validation
- `codecto fix` CLI command
- `github_pr.py` — PR creation integration

**Gap:**
- Risk reduction measurement after fix not wired end-to-end
- No learning from successful remediations
- Fix quality benchmarking not done

---

### Layer 14 — Engineering Memory: 15%

**What is built:**
- Scan cache (file-hash-based incremental scanning)
- SQLite/Supabase schema for historical scan storage (just wired in this session)
- `alembic upgrade head` migration system

**Gap:**
- `DBScan` write path not wired (S3, V1.1 item)
- No time-series queries
- No trend API
- No historical finding lifecycle tracking (introduced → active → fixed)

---

## Part 2 — Competitive Position

### Competitor Map

```
                     INTELLIGENCE DEPTH
          LOW                              HIGH
          
HIGH  │  Snyk / Dependabot     │  Endor Labs, Ox Security
      │  (Dep scanning only)   │  (Reachability + exposure mgmt)
SCAN  │                        │
DEPTH │  Checkov / KICS         │  ◆ CodeCTO (current)
      │  (IaC only)            │  (Detection + Graph + Reachability
      │                        │   + Ownership + Risk + Copilot)
      ├─────────────────────────┤
LOW   │  Bandit / ESLint        │  LinearB / Code Climate
SCAN  │  (Single language,      │  (Metrics but no security)
DEPTH │   no intelligence)      │
      │                        │  Sourcegraph / Qwiet
      │                        │  (Code graph, limited security)
```

---

### Head-to-Head Comparison

#### vs. Semgrep

| Dimension | Semgrep | CodeCTO |
|---|---|---|
| SAST detection depth | ★★★★★ (best-in-class rules engine) | ★★★☆☆ (Python-focused, expanding) |
| Multi-language | ★★★★★ (30+ languages) | ★★☆☆☆ (Python primary) |
| Custom rules | ★★★★★ (YAML DSL) | ★★☆☆☆ (Code-defined rules) |
| Reachability | ✗ No | ✓ Yes |
| Attack paths | ✗ No | ✓ Yes |
| Ownership | ✗ No | ✓ Yes |
| Risk attribution | ✗ No | ✓ Yes |
| Knowledge graph | ✗ No | ✓ Yes |
| AI Copilot | ✗ No | ✓ Yes (prototype) |
| Fix agent | ★★ (Autofix for some rules) | ★★★ (General fix agent) |
| Enterprise pricing | $$$ | OSS + Enterprise tier |
| **Summary** | Best SAST rules engine | Best intelligence layer |

**Our position:** Semgrep wins on raw detection breadth today. We win on everything after detection. Long-term: CodeCTO native SAST must close the gap; we can also integrate Semgrep as an external source.

---

#### vs. CodeQL

| Dimension | CodeQL | CodeCTO |
|---|---|---|
| Semantic analysis depth | ★★★★★ (taint tracking, dataflow) | ★★★☆☆ (call graph, no taint yet) |
| Multi-language | ★★★★★ (C/C++, Java, Python, JS, etc.) | ★★☆☆☆ (Python primary) |
| Query language | QL (powerful, steep learning curve) | Python (accessible) |
| Integration | GitHub-native | Universal |
| Reachability | ★★★ (dataflow-based) | ★★★★ (call graph + entrypoints) |
| Attack paths | ✗ No explicit attack paths | ✓ Yes, explicit paths |
| Ownership | ✗ No | ✓ Yes |
| Risk attribution | ✗ No | ✓ Yes |
| Copilot | ✗ No | ✓ Yes |
| Cost | Free (GitHub), paid enterprise | OSS core |
| **Summary** | Deepest semantic SAST | Broader intelligence platform |

**Our position:** CodeQL has deeper dataflow analysis. We have broader intelligence. We should add taint tracking to our graph engine (V2 item).

---

#### vs. Trivy

| Dimension | Trivy | CodeCTO |
|---|---|---|
| Container scanning | ★★★★★ | ✓ Basic |
| Dependency CVEs | ★★★★★ | ★★★ (growing) |
| IaC scanning | ★★★★ | ★★★ |
| K8s scanning | ★★★★ | ★★★ |
| SAST | ✗ No | ★★★ |
| Reachability | ✗ No | ✓ Yes |
| Attack paths | ✗ No | ✓ Yes |
| Ownership | ✗ No | ✓ Yes |
| Risk attribution | ✗ No | ✓ Yes |
| **Summary** | Best OSS infra scanner | Best post-detection intelligence |

**Our position:** Trivy is the best single-purpose infra/container scanner. We should integrate Trivy as an external source (the `ExternalScannerPlugin` bridge is designed for exactly this). Our native dependency scanner should benchmark against Trivy.

---

#### vs. Checkov / Bandit

| Dimension | Checkov / Bandit | CodeCTO |
|---|---|---|
| IaC/Python detection | ★★★★ | ★★★ |
| Intelligence layer | ✗ None | ★★★★ |
| Graph | ✗ None | ✓ Yes |
| Ownership | ✗ None | ✓ Yes |
| Copilot | ✗ None | ✓ Yes |
| **Summary** | Point detection tools | Intelligence platform |

**Our position:** These are point tools. We already surpass them on intelligence. We should close the gap on detection rules breadth.

---

#### vs. Endor Labs / Ox Security (Exposure Management)

| Dimension | Endor Labs / Ox | CodeCTO |
|---|---|---|
| Dependency reachability | ★★★★★ (best-in-class) | ★★★ |
| Supply chain risk | ★★★★★ | ★★★ |
| SAST | ✗ Aggregation only | ✓ Native |
| Architecture analysis | ✗ No | ✓ Yes |
| Knowledge graph | ✗ Limited | ✓ Full |
| Fix agent | ✗ No | ✓ Prototype |
| OSS availability | ✗ Commercial only | ✓ OSS core |
| Pricing | $$$$ Enterprise | OSS + Enterprise |
| **Summary** | Best dependency exposure mgmt | Broader platform, OSS-accessible |

**Our position:** Endor Labs and Ox are excellent at dependency reachability in enterprise scale. We have a broader intelligence stack and are OSS-accessible. Their strongest moat is enterprise sales, compliance reporting, and SBOM management. Our strongest differentiator is the full-stack intelligence model from code graph to fix agent.

---

#### vs. LinearB / Code Climate (Developer Intelligence)

| Dimension | LinearB / Code Climate | CodeCTO |
|---|---|---|
| DORA metrics | ★★★★★ | ✗ Not built |
| PR velocity tracking | ★★★★★ | ✗ Not built |
| Code quality metrics | ★★★★ | ★★★ |
| Security | ✗ No | ✓ Full stack |
| Ownership | ★★★ (team-based) | ★★★★ (code-level) |
| Risk intelligence | ✗ No | ✓ Yes |
| **Summary** | Engineering velocity metrics | Engineering risk intelligence |

**Our position:** These tools measure how fast teams ship. We measure what risk they're shipping. Both matter to CTOs. The long-term opportunity is combining both views in CodeCTO's Executive Intelligence layer (Layer 11).

---

#### vs. Sourcegraph / Qwiet AI (Code Graph Companies)

| Dimension | Sourcegraph / Qwiet | CodeCTO |
|---|---|---|
| Code search | ★★★★★ | ✗ Not a search tool |
| Graph traversal queries | ★★★★ | ★★★ (intelligence-focused) |
| Security focus | ✗ Limited (Sourcegraph) / ✓ Yes (Qwiet) | ✓ Full stack |
| Ownership | ✗ No | ✓ Yes |
| Attack paths | ✗ No (Sourcegraph) / ✓ Limited (Qwiet) | ✓ Yes |
| Fix agent | ✗ No | ✓ Prototype |
| OSS | ✓ OSS available | ✓ OSS |
| **Summary** | Code navigation tools | Security intelligence platform |

**Our position:** Sourcegraph is a code navigation and developer productivity tool. Qwiet is the closest competitor to CodeCTO in the graph + security space. We are more full-stack (detection through fix). Qwiet is ahead on enterprise sales and Java/C++ support.

---

## Part 3 — Honest Strengths and Gaps

### Where CodeCTO is Ahead of Most Competitors

1. **Full-stack architecture:** Detection → Graph → Reachability → Attack Paths → Ownership → Risk → Copilot → Fix Agent is a complete pipeline. No single competitor owns this end-to-end.

2. **Native-first with graph-backed intelligence:** We build our own detection engines AND our own intelligence stack. Most security tools are either pure detection (no intelligence) or pure aggregation (no native detection).

3. **Ownership-aware risk:** Combining code-level ownership resolution (CODEOWNERS + git blame) with risk attribution per owner is rare in the market. Most tools show "who wrote the file" but not "who is responsible for this risk."

4. **OSS accessibility:** Enterprise exposure management platforms (Endor, Ox, ArmorCode) are commercial-only and require enterprise contracts. CodeCTO is OSS-first.

5. **Pipeline observability:** The `metadata["pipeline"]` with per-stage timing and truthful status reporting (success/skipped/failed) is production-grade operational observability most CLI tools don't provide.

6. **Schema versioning contract:** `schema_version: "scan_result.v1"` in JSON and SARIF outputs enables consumer-safe evolution. Many security tools don't version their output schemas.

---

### Where We Must Improve

1. **Multi-language detection.** Python-first is correct for V1. But SAST and graph analysis for JavaScript, TypeScript, Java, and Go are table stakes for enterprise adoption. This is our most important V2 detection investment.

2. **Detection benchmarking.** We have not formally benchmarked our SAST rules against Semgrep or CodeQL. The vision requires measurable superiority. We need a benchmark suite.

3. **External scanner adapters.** We have `ExternalScannerPlugin` but no pre-built adapters for Trivy, Semgrep, or Checkov. These would make enterprise adoption dramatically faster.

4. **Enterprise scale.** We have not tested against large codebases (100K+ files, 1M+ LOC). Performance profiling and optimization is needed before enterprise sales.

5. **Dashboard write path.** The `DBScan` table is never populated (S3, V1.1). The dashboard is read-only from cache. This must be wired before the dashboard is customer-usable.

6. **Time-series and historical tracking.** Engineering Memory (Layer 14) is foundational but mostly unbuilt. Without it, every scan is stateless and we cannot answer "is this getting better or worse?"

7. **Taint tracking.** CodeQL's biggest competitive advantage is dataflow taint tracking (following tainted data from source to sink). Our graph has call edges but not data flow edges. This is a V2 SAST capability.

---

## Part 4 — Release Readiness Summary (V1.0)

| Item | Status |
|---|---|
| Core scan pipeline | ✅ Production-ready |
| All 10 native scanners | ✅ Shipped |
| Knowledge graph | ✅ Production-ready |
| Reachability analysis | ✅ Production-ready |
| Ownership engine | ✅ Production-ready |
| Risk attribution | ✅ Production-ready |
| SARIF / JSON / HTML reports | ✅ Production-ready |
| Schema versioning | ✅ Just completed (S2) |
| Metadata serialization | ✅ Just completed (B1) |
| Stage observability | ✅ Production-ready |
| Silent exception hardening | ✅ Just completed (S4) |
| Alembic migrations | ✅ Just completed |
| Supabase Postgres wired | ✅ Deployed |
| CI gates (review-pr, release-check) | ✅ Shipped |
| Copilot | ⚠️ Prototype (V1.1 hardening needed) |
| Fix agent | ⚠️ Prototype (V1.1 hardening needed) |
| Dashboard write path | ❌ Not wired (V1.1) |
| B3 (--ai-arch scoring) | ⚠️ Known gap (V1.1) |
| Multi-language graph | ❌ Not built (V2) |
| Detection benchmarks | ❌ Not done (V2) |

---

## Conclusion

CodeCTO V1.0 is the foundation of an Engineering Intelligence Platform, not just another scanner.

We have already built what most competitors have not: a full-stack pipeline from detection through graph-backed intelligence to AI copilot and fix agent. That is the moat.

The immediate work is solidifying what exists (V1.1: dashboard write path, B3 fix, multi-language preview) and benchmarking the native detection engines against industry leaders.

The medium-term work is expanding detection breadth (JavaScript, TypeScript, Java) and building the organizational intelligence and predictive layers that will make CodeCTO indispensable to engineering leaders, not just security engineers.

The long-term work is becoming the system where engineering decisions are made.

---

*This document should be updated after every major release and every significant competitive shift.*
