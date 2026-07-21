# Security Tools & Scan Pipeline — Native vs Compose

**Audience:** Customers, DevOps, and engineers integrating Trivy, Semgrep, Gitleaks, CodeQL  
**Architecture authority:** VPAS compute plane + `ScanService` staged pipeline  
**Last updated:** 2026-07-21

---

## Core idea

Venruk is **one intelligence platform**, not a single scanner. You can run:

1. **Native only** — Venruk built-in scanners (SAST, secrets, deps, architecture, docker/k8s/tf, …)
2. **Compose mode** — external OSS or vendor tools normalized into Venruk `Finding` objects, then **same** correlation, reachability, governance, dashboard, and fix loops

External tools **feed** the `external` scanner plugin. They do **not** replace VPAS.

---

## Two ways to add external tools

| Mode | Who runs the tool | When to use |
|------|-------------------|-------------|
| **A. OSS runners (`with_runners`)** | Venruk invokes binary if installed | Local dev, simple CI — `semgrep`, `trivy`, `gitleaks` |
| **B. Ingest / SARIF compose** | Customer CI runs tool; Venruk ingests report | CodeQL, Trivy image scan, Sonar, Checkov, any SARIF |

Both land in `.venruk-reports/` and are parsed during `venruk scan` by the **`external`** plugin.

---

## Pipeline A — Native only (no Trivy/Semgrep/CodeQL)

```mermaid
flowchart LR
    Repo[Repository]
    D[Discovery]
    S[Native scanners]
    C[Correlation]
    G[Knowledge graph]
    E[Enrichment]
    R[Risk scoring]
    SR[ScanResult]
    IS[.venruk/store]
    Dash[Dashboard / CLI / API]

    Repo --> D --> S --> C --> G --> E --> R --> SR --> IS --> Dash
```

**Customer commands:**

```bash
venruk init
venruk scan .
venruk scan . --profile security
venruk dashboard start
```

**Native coverage includes:**

- SAST, secrets, dependency/license analysis
- Architecture / ImportGraph
- Dockerfile, Kubernetes, Terraform, web header config rules (`CC-INFRA-*`)

**Gaps intentionally delegated to compose:**

- Container **image CVEs** and registry scans
- CodeQL-specific semantic analysis
- Customer’s existing Semgrep org rule packs

Details: [../enterprise/TRIVY_COMPOSE_INFRA.md](../enterprise/TRIVY_COMPOSE_INFRA.md)

---

## Pipeline B — Compose with OSS runners

Venruk runs the external binary **before** native scanners when configured.

```mermaid
flowchart LR
    OSS[run_oss_runners<br/>semgrep | trivy | gitleaks]
    RD[.venruk-reports/]
    D[Discovery]
    S[Native + external plugin]
    C[Correlation → Graph → Risk]

    OSS --> RD --> S
    D --> S --> C
```

**Modules:** `scanners/external/runners/` · `stages/scanning.py` · `scanners/external/plugin.py`

**One-shot CLI:**

```bash
venruk scan . --with-runners semgrep,trivy,gitleaks
```

**Persistent config (`.venruk.yml`):**

```yaml
scan:
  with_runners:
    - semgrep
    - trivy
    - gitleaks
```

**Requirements:**

- Binaries on PATH (`trivy`, `semgrep`, `gitleaks`)
- If missing: runner **skipped** (non-fatal) — scan continues native-only

**Default Trivy runner** (`TrivyRunner`):

```bash
trivy fs --format json --output .venruk-reports/trivy.json <repo-root>
```

For **container images**, use Pipeline C (SARIF ingest) — the built-in runner is filesystem-oriented.

---

## Pipeline C — Ingest / SARIF compose

Customer or CI runs the tool, then Venruk ingests output.

```mermaid
flowchart TB
    subgraph CustomerCI
        T1[trivy image → SARIF]
        T2[codeql → SARIF]
        T3[semgrep → JSON]
    end
    IN[venruk ingest]
    RD[.venruk-reports/]
    EXT[external plugin]
    NAT[native scanners]
    UNIFY[Correlation + reachability + governance]

    T1 & T2 & T3 --> IN --> RD --> EXT
    NAT --> UNIFY
    EXT --> UNIFY
```

**Canonical CLI:**

```bash
venruk ingest results.sarif --format sarif --project-root .
venruk ingest report.json --format auto --project-root .
venruk scan .
# or external-only pass:
venruk scan . --external
```

**Supported formats:**

| Format | Example tools |
|--------|---------------|
| SARIF 2.1 | CodeQL, Trivy (SARIF), Semgrep SARIF, Sonar, Checkov |
| Semgrep JSON | `results` + `errors` shape |
| Trivy JSON | top-level `Results` |
| Gitleaks JSON | leak array |

**SARIF path:** `scanners/external/sarif_normalizer.py` → canonical `Finding` + dedupe.

**Note:** Some enterprise docs say `venruk scan import-sarif` — prefer **`venruk ingest`** + **`venruk scan`** ([../enterprise/compose-with-codeql.md](../enterprise/compose-with-codeql.md)).

---

## Pipeline D — Full compose (native + CodeQL + Trivy) — CI pattern

Dogfooded in `.github/workflows/venruk-with-codeql.yml`:

```yaml
# 1) CodeQL → SARIF artifact
# 2) Native scan
venruk scan --format json --output venruk-native.json .

# 3) Ingest SARIF
venruk ingest sarif-results/*.sarif --format sarif --project-root .

# 4) Optional OSS runners in same job
venruk scan . --with-runners trivy,semgrep

# 5) Policy gate
venruk ci
```

**Customer template (Trivy image + native infra):**

```yaml
- name: Venruk native infra
  run: venruk scan --scanners docker,kubernetes,terraform,config_audit .

- name: Trivy image CVEs
  run: trivy image --format sarif -o trivy.sarif $IMAGE

- name: Compose into Venruk
  run: |
    venruk ingest trivy.sarif --format sarif --project-root .
    venruk scan .

- name: Policy gate
  run: venruk ci
```

From [../enterprise/TRIVY_COMPOSE_INFRA.md](../enterprise/TRIVY_COMPOSE_INFRA.md).

---

## With vs without external tools

| Stage | Native only | With compose |
|-------|-------------|--------------|
| Discovery | same | same |
| Pre-scan OSS runners | skipped | optional semgrep/trivy/gitleaks |
| Scanners | native only | native + **external** |
| Findings source | Venruk rules | Venruk + imported reports |
| Correlation / graph | same engine | **same** — unified set |
| Reachability | same | same |
| Dashboard / fix / CI gate | same | same UX |

**Without compose you lose:** image CVE depth, CodeQL-specific analysis, reuse of existing Semgrep/CodeQL CI — **not** the Venruk dashboard or fix loop.

**Compose alone does not give you:** GitHub App PR bot (PR-01), provenance passport (B6), or MCP — those are separate product layers on the snapshot.

---

## Tool guidance

| Tool | Native overlap | Compose value |
|------|----------------|---------------|
| **Trivy** | Dockerfile/k8s/tf **config** rules | **Image/OS/package CVEs**, registry scans |
| **Semgrep** | Native SAST + rule packs | Customer/org Semgrep rules |
| **Gitleaks** | Native secrets | Teams standardized on Gitleaks output |
| **CodeQL** | Native SAST + reachability | Existing GitHub CodeQL workflows |
| **Sonar / Checkov** | Partial | SARIF ingest — keep vendor investment |

**Rule of thumb:** Native first for day-one and unified graph. Compose when you need **depth** (CVEs) or **existing CI investment**.

---

## Staged pipeline (implementation)

All paths converge in `ScanService`:

```
Discovery → ScannerStage → Correlation → Graph → Enrichment → Risk
```

| Step | Path |
|------|------|
| Orchestration | `app/scan_service.py` |
| OSS runners | `scanners/external/runners/__init__.py` |
| External plugin | `scanners/external/plugin.py` |
| Ingest CLI | `cli/commands/ingest.py` |
| Scan CLI | `cli/commands/scan.py` (`--with-runners`, `--external`) |
| Config | `core/config.py` → `scan.with_runners` |
| Staging dir | `<repo>/.venruk-reports/` |
| Persistence | `.venruk/store/` IntelligenceSnapshot |

---

## Tier notes

From [../PRODUCTION_READINESS/FRONTEND/venruk_tiering_and_usage_caps.md](../PRODUCTION_READINESS/FRONTEND/venruk_tiering_and_usage_caps.md):

- Findings are **not** metered per review
- Tiers gate repos, depth, fleet, and governance features
- Free: full native suite; Pro+: execution, publishing, graph; Enterprise: fleet policies

---

## Related docs

- [CI_CHECKS_EXPLAINED.md](./CI_CHECKS_EXPLAINED.md)
- [../enterprise/compose-with-trivy.md](../enterprise/compose-with-trivy.md)
- [../enterprise/compose-with-codeql.md](../enterprise/compose-with-codeql.md)
- [../VENRUK_COMPLETE_PRODUCT_GUIDE.md](../VENRUK_COMPLETE_PRODUCT_GUIDE.md)

---

END
