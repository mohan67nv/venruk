# Venruk Generations, Scan Model & Competitive Position

**Version:** 1.0  
**Status:** Product Reference  
**Audience:** Founders, product, engineers, investors  
**Related:** `PRODUCT_VISION.md`, `VENRUK_PRODUCT_ARCHITECTURE.md`, `GA10_ARCH_BLUEPRINT.md`

---

## Why Gen1 Is NOT Part of `venruk scan`

Venruk has **two separate planes**:

```
WRITE PLANE (collect raw facts)          READ PLANE (reason over facts)
─────────────────────────────          ────────────────────────────────
venruk scan                            Gen1 / Gen2 / Gen3 / Gen4 / Gen5
```

### What `venruk scan` Does (Write Plane)

It **reads your code once** and produces **facts**:

| Output | Example |
|---|---|
| Findings | "SQL injection in `auth.py:42`" |
| Knowledge Graph | files → functions → calls |
| Reachability | "Is this finding actually reachable?" |
| Attack paths | "User input → handler → DB query" |
| Ownership | "Team Platform owns this file" |
| CTO Score | Security / quality / architecture grades |

This is **data collection + pipeline intelligence** (graph, reachability). It runs automatically in six pipeline stages.

### What Gen1 Does (Read Plane)

Gen1 **never touches source files**. It reads **`IntelligenceContext`** (loaded scan data) and **reasons**:

| Gen1 Engine | Question It Answers |
|---|---|
| Repository DNA | "What kind of repo is this?" |
| Knowledge Engine | "What entities and relationships exist?" |
| Reasoning Engine | "What engineering decisions should we make?" |
| Correlation Engine | "What root causes connect these findings?" |
| Evolution Engine | "How did this repo change across scans?" |
| Repository Memory | "What do we remember from all past scans?" |
| Capabilities | "What capabilities exist? Any duplicates?" |
| Impact / Explainability | "What breaks if I change X? Why?" |

**Trigger:** programmatic — not automatic in CLI scan today:

```python
platform = EngineeringIntelligencePlatform(context=ctx)
result = platform.analyze()   # Gen1 runs HERE
memory.merge_scan(...)        # memory accumulates HERE
```

### Why They Are Separate (By Design)

1. **Performance** — scan should finish fast; reasoning can run async or on schedule
2. **Reusability** — run Gen1 many times on the same scan without re-scanning
3. **Compound intelligence** — memory grows across scans; scan is point-in-time
4. **Architecture rule** — Gen1 engines obey `PLATFORM_INVARIANT_NO_TRAVERSAL` (no filesystem reads)
5. **Enterprise** — CI runs scan on every PR; org reasoning runs nightly on the fleet

### Analogy

| | Real World |
|---|---|
| `venruk scan` | Medical lab test (blood work) |
| Gen1 engines | Doctor interpreting results + medical history |
| Gen2 | Hospital system comparing patients across departments |
| Gen3 | Longitudinal study — trends over years |

You would not re-draw blood every time the doctor wants a second opinion.

---

## Every Generation — What It Is, When It Runs, Relation to Scan

```mermaid
flowchart TB
    SCAN["venruk scan<br/>(Write Plane)"]
    STORE["Intelligence Store"]
    CTX["IntelligenceContext"]

    G1["Gen1: EngineeringIntelligencePlatform<br/>Repository Intelligence"]
    G2["Gen2: EngineeringIntelligenceFabric<br/>Organization Intelligence"]
    G3["Gen3: LearningFabric<br/>Engineering Learning"]
    G4["Gen4: AI Copilot<br/>Natural Language Interface"]
    G5["Gen5: Autonomous Engineering<br/>(Planned)"]

    SCAN --> STORE --> CTX --> G1
    G1 --> G2
    G2 --> G3
    G1 & G2 & G3 --> G4
    G4 --> G5
```

| Gen | Name | Runs During Scan? | Trigger | Status |
|---|---|---:|---|---|
| **Scan** | Data collection | ✅ Yes — this IS scan | `venruk scan` | ✅ Built |
| **Gen1** | Repository Intelligence | ❌ No | `platform.analyze()` after load | ✅ Built |
| **Gen2** | Organization Intelligence | ❌ No | Register repos + `notify_scan_complete()` | ✅ Built |
| **Gen3** | Engineering Learning | ❌ No | `learning_fabric.snapshot_now()` on schedule | ✅ Built |
| **Gen4** | AI Engineering Copilot | ❌ No | User asks in chat / CLI / IDE | 📋 Blueprint only |
| **Gen5** | Autonomous Engineering | ❌ No | Policy-driven automation | 📋 Planned (no blueprint yet) |

---

## Gen2 — Organization Intelligence

**Question:** "What's true across ALL our repos?"

**NOT part of scan.** Runs when you:

- Register repos in `EngineeringIntelligenceFabric`
- Call `notify_scan_complete()` after each repo scan
- Query org APIs: health, portfolio, risks, search, duplicate capabilities

**Example:** "We have auth implemented 4 different ways across 30 repos."

---

## Gen3 — Engineering Learning

**Question:** "What changed over time? Are we improving?"

**NOT part of scan.** Runs when you:

- Periodically call `LearningFabric.snapshot_now(fabric)` (weekly / daily)
- Query: patterns, trends, outcomes, historical search

**Example:** "Security score dropped 12% over 6 months in the payment domain."

---

## Gen4 — AI Engineering Copilot (Planned)

**Question:** "Explain our engineering in natural language."

**NOT part of scan.** It is an **interface layer only** — consumes Gen1 / Gen2 / Gen3, never creates intelligence.

**Example questions:**

- "What does auth look like across the org?"
- "Show evidence for this risk assessment"
- "What changed in security posture last quarter?"

**Key rule:** Every answer must be traceable to a `PlatformResult` — no hallucination.

**Status:** `GA10_ARCH_BLUEPRINT.md` — architecture only, no implementation yet.

---

## Gen5 — Autonomous Engineering (Planned)

From `GENERATION_DEVELOPMENT_LIFECYCLE.md`:

> **Generation 5 — Autonomous Engineering**

No detailed blueprint exists yet. Based on the mental model and roadmap, Gen5 would likely:

- **Act** on Gen1–4 recommendations (not just explain them)
- Run policy-governed automation: create tickets, trigger scans, propose PRs, enforce standards
- Stay grounded in evidence from Gen1–3
- Keep human-in-the-loop by default (constitution: "humans decide")

**Example:** "Duplicate auth detected in 3 repos → auto-create consolidation initiative → assign to platform team → track outcome in Gen3."

**Status:** Concept only — after Gen4 is frozen.

---

## Also on the Roadmap (Not a "Generation")

From the product roadmap:

| Phase | What |
|---|---|
| **GA-10** | Enterprise Dashboard |
| **GA-11** | Cloud SaaS (multi-tenant) |

These are **delivery / deployment** layers, not intelligence generations.

---

## Complete Product Journey (How It All Connects)

```
Developer runs: venruk scan
        ↓
[Scan Pipeline] findings + graph + reachability + attack paths
        ↓
[Intelligence Store] persist ScanResult          ← wiring pending
        ↓
[Gen1] platform.analyze() → DNA, reasoning, memory
        ↓
[Gen2] fabric.notify_scan_complete() → org health, duplicates, risks
        ↓
[Gen3] learning.snapshot_now() → trends, patterns, history
        ↓
[Gen4] copilot.ask("why is payment repo risky?") → NL answer + evidence
        ↓
[Gen5] autonomous.execute(recommendation) → governed action
```

**Only step 1 is automatic today via CLI.** Steps 2–6 are built as APIs but need CI / fleet wiring and Gen4 / Gen5 implementation.

---

## One-Line Summary Per Stage

| | What It Is | Part of `venruk scan`? |
|---|---|---|
| **Scan** | Collect facts from code | ✅ Yes |
| **Gen1** | Reason about one repo | ❌ Separate API call |
| **Gen2** | Reason about the org | ❌ Fleet registration + API |
| **Gen3** | Learn from history | ❌ Scheduled snapshots |
| **Gen4** | Ask in plain English | ❌ Chat interface |
| **Gen5** | Act with governance | ❌ Policy automation |

---

## Competitive Positioning

### Where Venruk Stands TODAY (Gen1–3 Built, Gen4–5 Planned)

| Category | Leaders | Venruk Today |
|---|---|---|
| **SAST / secrets / deps** | SonarQube, Snyk, Semgrep | ✅ Comparable scanners + **reachability + attack paths** (stronger than basic SAST) |
| **Code search / Q&A** | Sourcegraph, GitHub Copilot | ⚠️ Partial — capability search exists; no NL copilot yet (Gen4) |
| **Service catalog** | Backstage, Cortex | ⚠️ Auto-discovery via DNA / capabilities; no full catalog UI yet |
| **Engineering analytics** | LinearB, Jellyfish | ❌ Different category — Venruk is code intelligence, not productivity metrics |
| **Runtime monitoring** | Datadog, Sentry | ❌ Different category — Venruk is design-time, not runtime |
| **AI code generation** | Cursor, Claude Code | ❌ Not competing — Venruk explains / decides, doesn't write code |
| **Org-wide intelligence** | No direct competitor | ✅ **Unique** — Gen2 federation + duplicate detection |
| **Historical learning** | No direct competitor | ✅ **Unique** — Gen3 snapshots + patterns + outcomes |
| **Explainability / trust** | Weak everywhere | ✅ **Strong differentiator** — deterministic reasoning, evidence chains |
| **Enterprise SaaS** | SonarQube Cloud, Snyk | ❌ Not yet — GA-11 Cloud SaaS planned |
| **Compound intelligence** | Nobody | ✅ **Architectural moat** — memory grows with every scan |

### Honest Summary Today

Venruk is **not yet a finished product competing head-to-head with SonarQube or Snyk** on market maturity. It is an **architecturally advanced platform** with:

- Better **depth** than scanners (graph + reachability + reasoning)
- **Unique org + time dimensions** no competitor has fully built
- **Missing:** polished SaaS, copilot UI, scan → store wiring, Gen4 / Gen5

**Category today:** "Advanced engineering intelligence platform in build phase" — closer to **Sourcegraph + Backstage + SonarQube** combined, but not all layers shipped to users yet.

---

### Where Venruk Stands AFTER Gen5 (Full Vision)

| Capability | SonarQube | Snyk | Sourcegraph | Backstage | **Venruk (Gen5)** |
|---|---|---|---|---|---|
| Security scanning | ✅ | ✅ | ❌ | ❌ | ✅ |
| Reachability / attack paths | ❌ | partial | ❌ | ❌ | ✅ |
| Repo intelligence (DNA, reasoning) | ❌ | ❌ | ❌ | ❌ | ✅ |
| Institutional memory | ❌ | ❌ | ❌ | ❌ | ✅ |
| Org federation (500 repos) | ❌ | partial | partial | manual | ✅ |
| Duplicate capability detection | ❌ | ❌ | ❌ | ❌ | ✅ |
| Historical learning / trends | ❌ | ❌ | ❌ | ❌ | ✅ |
| Evidence-backed NL copilot | ❌ | ❌ | partial | ❌ | ✅ Gen4 |
| Autonomous governed actions | ❌ | ❌ | ❌ | ❌ | ✅ Gen5 |
| Deterministic explainability | ❌ | ❌ | ❌ | ❌ | ✅ |
| Compound intelligence (moat) | ❌ | ❌ | ❌ | ❌ | ✅ |
| Air-gapped / self-hosted | partial | partial | ✅ | ✅ | ✅ |
| Trust / compliance foundation | partial | partial | ❌ | ❌ | ✅ |

### Category After Gen5

**Engineering Intelligence Platform** — a category Venruk would largely **define**, not compete inside an existing one.

### Moat After Gen5

```
Competitors can copy scanners.
Competitors CANNOT copy:
  → 3 years of your org's accumulated memory
  → Federated patterns across 500 repos
  → Historical snapshots + outcome learning
  → Evidence chains auditors trust
```

That compound data is the **network-effect equivalent** for engineering intelligence.

---

## Bottom Line

| | Today | After Gen5 |
|---|---|---|
| **Product maturity** | Advanced architecture, partial user-facing delivery | Full platform |
| **Competitive category** | Scanner + emerging intelligence | Engineering Intelligence Platform |
| **Unique moat** | Architecture + Gen1–3 APIs | Compound org memory + copilot + autonomy |
| **Main gap** | Wiring, SaaS, Gen4 / Gen5, polish | Execution and go-to-market |

---

*For technical architecture, see `VENRUK_PRODUCT_ARCHITECTURE.md`. For product vision and use cases, see `PRODUCT_VISION.md`. For Gen4 design, see `GA10_ARCH_BLUEPRINT.md`.*
