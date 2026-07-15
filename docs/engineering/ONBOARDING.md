# Venruk Engineering Onboarding

**Audience:** Contributors, reviewers, and AI coding agents  
**Last updated:** 2026-07-02  

---

## Quick start

```bash
uv pip install -e ".[dev]"
make check          # Scoped Wave gate — run before every PR
make check-full     # Full repo target (may fail until MRP-08)
```

---

## CI philosophy: progressive hardening

Venruk is a large repository with ~3,900 pre-existing lint findings. We **do not** block all delivery on instant full-repo cleanup.

Instead:

1. **Make debt visible** — [TECHNICAL_DEBT.md](./TECHNICAL_DEBT.md), [ruff.toml](../../ruff.toml)  
2. **Gate new work** — paths in `scripts/ci/*-gate-paths.txt` must stay clean  
3. **Expand scope each MRP** — roadmap in [WAVE_A_EXECUTION.md](../platform_improvement/waves/WAVE_A_EXECUTION.md)  
4. **Never regress scanners** — benchmark + recall gates always run  
5. **Converge** — `make check` becomes `make check-full` by MRP-08  

---

## Make targets

| Target | Purpose |
|---|---|
| `make check` | **PR gate** — lint-gate, format-gate, test-gate, typecheck-gate, benchmark-scanner |
| `make check-full` | Full lint + format + mypy + all tests (Wave B north star) |
| `make lint` | Full-repo Ruff (informational / burn-down) |
| `make lint-gate` | Essential rules F,E,W,I on gate paths only |
| `make benchmark-scanner` | OWASP recall + taint coverage tests |
| `make validate-pr-learning` | Validate `pr_issue_learning_dataset.json` schema |
| `make check-pr-learning-reminder` | Warn/fail when CI paths change without dataset update |
| `make tech-debt-dashboard` | Internal Face dogfood — Rich terminal + `docs/engineering/dashboard.{md,html,json}` |

Gate paths are **not hidden in Makefile** — they live in:

- `scripts/ci/lint-gate-paths.txt`
- `scripts/ci/format-gate-paths.txt`
- `scripts/ci/test-gate-paths.txt`
- `scripts/ci/typecheck-gate-paths.txt`

---

## Wave strategy

| Wave | Sprints | Focus |
|---|---|---|
| **A** (done) | MRP-01 → MRP-04 | Scanner baseline, OSS compose, GATE-A1 |
| **B** | MRP-05 → MRP-08 | Platform hardening, lint/test expansion |
| **C–D** | MRP-09+ | Enterprise, re-qualification |

Current status: **Wave A complete (GATE-A1 PASS)**. Wave B prep engineering docs in place.

---

## Contributor workflow

1. Create branch from `dev`  
2. Implement change — **gate paths must pass** `ruff check --select F,E,W,I`  
3. Add/update tests in gate scope when touching gated modules  
4. Run `make check`  
5. **If fixing CI/PR gates:** append to [pr_issue_learning_dataset.json](./pr_issue_learning_dataset.json) — see [PR_ISSUE_LEARNING_REGISTRY.md](./PR_ISSUE_LEARNING_REGISTRY.md)  
6. Open PR — GitHub Actions runs `make check` (`.github/workflows/venruk-check.yml`)  
7. If excluding a test, update [EXCLUDED_TESTS.md](./EXCLUDED_TESTS.md) (discouraged)  

---

## PR / CI issue learning (mandatory for gate fixes)

When you fix a CI failure, PR review block, or workflow issue, append one structured entry **in the same PR**:

```bash
uv run python scripts/engineering/pr_issue_learning.py append \
  --category ci_dogfood_gate \
  --subsystem "..." \
  --symptom "..." \
  --root-cause "..." \
  --fix-pattern "..." \
  --fix-type code \
  --files-touched path/to/file.py \
  --commit-refs "$(git rev-parse --short HEAD)"
make validate-pr-learning
```

CI enforces: changing CI-fix paths without updating the dataset fails the PR check. Agents: see `.cursor/rules/pr-issue-learning-dataset.mdc`.

---

## Mandatory PR gates (non-negotiable)

Every PR must pass `make check`:

| Gate | Tool | Scope |
|---|---|---|
| Lint | Ruff F,E,W,I | Gate paths |
| Format | Ruff format | Gate paths |
| Typecheck | mypy strict | Gate paths (expanding) |
| Regression | pytest | Gate paths |
| Benchmark | pytest | OWASP recall ≥60%, taint coverage |

Scanner quality must not regress while features ship.

---

## Configuration

| File | Role |
|---|---|
| [ruff.toml](../../ruff.toml) | Lint rules + documented per-file ignores |
| [pyproject.toml](../../pyproject.toml) | Package, pytest, mypy |
| [Makefile](../../Makefile) | Gate orchestration |

---

## Dogfooding

```bash
make scan          # venruk scan on repo root
make scan-full     # enterprise profile
uv run python scripts/venruk_dashboard.py   # Venruk analyzing Venruk (shim: tech_debt_dashboard.py)
```

---

## Related

- [TECHNICAL_DEBT.md](./TECHNICAL_DEBT.md)  
- [PR_ISSUE_LEARNING_REGISTRY.md](./PR_ISSUE_LEARNING_REGISTRY.md)  
- [EXCLUDED_TESTS.md](./EXCLUDED_TESTS.md)  
- [TECH_DEBT_DASHBOARD.md](./TECH_DEBT_DASHBOARD.md)  
- [CONTRIBUTING.md](../../CONTRIBUTING.md)  
