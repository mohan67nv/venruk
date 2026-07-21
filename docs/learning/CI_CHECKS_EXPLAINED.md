# Venruk GitHub CI Checks — Explained

**Audience:** Engineers and reviewers reading PR check results on GitHub  
**Repo:** `venruk` (dogfood CI — customer repos follow a similar pattern via `venruk ci` / GitHub App in P-08)  
**Last updated:** 2026-07-21

---

## What you see on a pull request

GitHub lists **workflow name / job name** as separate rows. The same workflow often runs twice:

| Event | When it fires |
|-------|----------------|
| `pull_request` | Opening or updating a PR |
| `push` | Pushing commits to a branch (including PR branches) |

**Four workflows × two events ≈ 8–9 green rows** is normal — not nine independent systems.

**“Merging can be performed automatically”** means **no git merge conflicts** with the base branch. It is **not** Venruk auto-merge or PR-05 auto-approve.

---

## Quick map: ours vs hybrid vs GitHub platform

| Check on GitHub | Owner | Workflow file |
|-----------------|-------|---------------|
| **Venruk Check / check** | **Venruk** | `.github/workflows/venruk-check.yml` |
| **Venruk Intelligence / intelligence** | **Venruk** | `.github/workflows/venruk-intelligence.yml` |
| **Scanner Benchmark / owasp-recall** | **Venruk** | `.github/workflows/scanner-benchmark.yml` |
| **Venruk with CodeQL Compose / codeql** | **Hybrid** (GitHub CodeQL inside Venruk workflow) | `.github/workflows/venruk-with-codeql.yml` |
| **Venruk with CodeQL Compose / venruk-native-and-compose** | **Venruk** (uses CodeQL SARIF as input) | same file, job 2 |

All rows run on **GitHub Actions** (GitHub’s CI platform). Only the **`codeql` job** uses GitHub’s **CodeQL analyzer**. Everything else is Venruk gates, scans, and benchmarks.

**Not on every PR:**

| Workflow | Purpose |
|----------|---------|
| `venruk-check-full-nightly.yml` | Nightly full `make check-full` (includes full-repo lint) |
| `venruk-learning-snapshot.yml` | Gen3 learning snapshot recording |
| `production-release.yml` | Release / MP6 maintenance gate |

---

## 1. Venruk Check (`venruk-check.yml`)

**Purpose:** Main **PR merge gate** for the Venruk repo.

**Triggers:** `pull_request`, `push` to `main`, `master`, `dev`

| Step | What it validates |
|------|-------------------|
| PR learning reminder | On PRs: reminds if CI fixes need a `pr_issue_learning` dataset entry |
| FND1 SLO validation | `venruk.platform.slo.VENRUK_SLOS` definitions are valid |
| Snapshot integrity | `venruk platform verify-snapshots .` when snapshots exist |
| **`make check`** | Primary gate — see below |
| Trivy filesystem scan | `aquasecurity/trivy-action` on repo root (CRITICAL/HIGH; `exit-code: 0` here — informational) |
| Bandit | Python security lint on `src/venruk` |

### What `make check` includes

```
check = validate-pr-learning + lint-gate + lint-imports + format-check-gate
      + typecheck-gate + test-gate + benchmark-scanner
```

| Sub-target | Meaning |
|------------|---------|
| `validate-pr-learning` | PR issue learning dataset schema |
| `lint-gate` | Ruff on gate paths only (not full repo) |
| `lint-imports` | Import boundary rules |
| `format-check-gate` | Format check on gate paths |
| `typecheck-gate` | Type check on gate paths |
| `test-gate` | Pytest on `scripts/ci/test-gate-paths.txt` |
| `benchmark-scanner` | Scanner benchmark smoke |

---

## 2. Venruk Intelligence (`venruk-intelligence.yml`)

**Purpose:** Dogfood intelligence loop + PR review gate.

```bash
venruk intelligence run --profile security
# pull_request only:
venruk review-pr --strict-reachability
```

Precursor to customer **PR-02** review agent (P-08 GitHub App).

---

## 3. Scanner Benchmark (`scanner-benchmark.yml`)

**Purpose:** OWASP-oriented scanner recall/quality — product accuracy gate.

```bash
pytest tests/benchmark/scanner/ -v --tb=short
```

---

## 4. Venruk with CodeQL Compose (`venruk-with-codeql.yml`)

**Purpose:** Merge GitHub CodeQL findings into Venruk’s unified intelligence path.

**Job A — `codeql`:** GitHub CodeQL (Python + JS) → SARIF artifact (`upload: false` — not GitHub Code Scanning UI).

**Job B — `venruk-native-and-compose`:**

```bash
venruk scan --format json --output venruk-native.json .
venruk ingest <file>.sarif --format sarif --project-root .
pytest tests/benchmark/scanner/test_gate_ne1.py -q
pytest tests/unit/platform/test_native_engine_gates_ne_8.py -q
```

See [SECURITY_TOOLS_COMPOSE_PIPELINE.md](./SECURITY_TOOLS_COMPOSE_PIPELINE.md).

---

## Architecture diagram (CI on this repo)

```mermaid
flowchart TB
    subgraph PR["GitHub Pull Request"]
        Code[Your commit]
    end

    subgraph GHA["GitHub Actions"]
        VC[Venruk Check]
        VI[Venruk Intelligence]
        SB[Scanner Benchmark]
        CQ[CodeQL analyze]
        VN[Venruk native + compose]
    end

    subgraph VenrukCore["Venruk on runner"]
        Scan[venruk scan pipeline]
        Store[.venruk/store]
    end

    Code --> VC & VI & SB & CQ
    CQ -->|SARIF| VN --> Scan --> Store
    VI --> Scan
```

---

## Customer CI vs this repo

| Layer | Venruk repo (today) | Customer repo (GA target) |
|-------|---------------------|---------------------------|
| Merge gate | `make check` in Actions | `venruk ci` or GitHub Check (PR-01) |
| PR review | `venruk review-pr` | GitHub App webhook |
| External tools | CodeQL compose workflow | Trivy/Semgrep/CodeQL + `venruk ingest` |
| Dashboard | N/A in CI | `venruk dashboard` / cloud Face |

---

## Troubleshooting

| Symptom | Workflow | First action |
|---------|----------|--------------|
| Unit test failure | Venruk Check | `make test-gate` locally |
| Lint/format/type | Venruk Check | `make lint-gate` |
| PR review / reachability | Venruk Intelligence | `venruk review-pr --strict-reachability` |
| Scanner accuracy | Scanner Benchmark | `pytest tests/benchmark/scanner/` |
| CodeQL failure | codeql job | Check CodeQL init |
| Compose / NE gate | venruk-native-and-compose | `venruk scan .` + ingest + NE pytest |

---

## Related docs

- [SECURITY_TOOLS_COMPOSE_PIPELINE.md](./SECURITY_TOOLS_COMPOSE_PIPELINE.md)
- [../enterprise/TRIVY_COMPOSE_INFRA.md](../enterprise/TRIVY_COMPOSE_INFRA.md)
- [../enterprise/compose-with-codeql.md](../enterprise/compose-with-codeql.md)

---

END
