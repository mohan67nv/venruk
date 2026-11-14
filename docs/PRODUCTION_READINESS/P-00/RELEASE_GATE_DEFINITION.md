# P-00 Release Gate Definition

**Status:** ACTIVE (Sprint P-00)  
**Owner:** Platform Engineering  
**Last updated:** 2026-07-14

Defines which checks must pass for each release tier until GA.

---

## Release tiers

| Tier | When | Required checks |
|------|------|-----------------|
| **PR** | Every pull request | `make check` (progressive gate) |
| **Nightly** | Daily 02:00 UTC | `make check-full` |
| **Release candidate** | Pre-GA tags | `make check-full` green + manual smoke |
| **GA** | `1.0.0` | All `06_GA_CHECKLIST.md` P0 items + P-10 exit |

---

## `make check` (PR gate)

```bash
make check
```

Composes:

1. `validate-pr-learning`
2. `lint-gate` — Ruff F,E,W,I on gate paths only
3. `lint-imports`
4. `format-check-gate`
5. `typecheck-gate`
6. `test-gate` — paths in `scripts/ci/test-gate-paths.txt`
7. `benchmark-scanner`

**Policy (P-00):** PRs merge only when `make check` is green. Document exclusions in `docs/engineering/EXCLUDED_TESTS.md`.

---

## `make check-full` (nightly / RC / GA)

```bash
make check-full
```

Composes:

1. `lint` — full repo Ruff
2. `format-check` — full repo
3. `typecheck` — full `src/venruk`
4. `test` — full `pytest tests/`

**Policy (P-00):** Nightly workflow runs this. GA release blocked until green (tests first; lint burn-down tracked separately).

---

## Sprint P-00 → GA progression

| Milestone | Test requirement | Lint requirement |
|-----------|------------------|------------------|
| P-00 exit | `test-gate` green | Gate-path lint green (current) |
| P-06 exit | `pytest tests/` green | Gate-path lint green |
| P-10 GA | `check-full` green | Full lint MRP-08 target |

---

## Version & PyPI policy

| Stage | Version | Classifier |
|-------|---------|------------|
| Today | `0.2.0` | Alpha |
| P-00 | Policy only | See [P-00/GA_PACKAGING_POLICY.md](./P-00/GA_PACKAGING_POLICY.md) |
| GA (P-10) | `1.0.0` | Production |

---

## Manual release workflow

Production tags use `.github/workflows/production-release.yml` with `environment: production`.

**P-00 addition:** RC tags require evidence that nightly `check-full` passed within 7 days.

---

## Smoke after deploy

1. `venruk version`
2. `venruk scan .` on demo fixture
3. `venruk dashboard` health + `/health/ready`
4. Design-partner tenant login (staging)

---

END
