# PR / CI Issue Learning Registry

**Purpose:** Capture resolved pull-request and CI failures as structured learning data for future **auto-fix**, **false-positive prediction**, and **FleetPatternAggregator**-style outcome tracking.

**Machine-readable dataset:** [pr_issue_learning_dataset.json](./pr_issue_learning_dataset.json)  
**Schema version:** `venruk-pr-issue-learning/1.0`  
**Last updated:** 2026-07-02

---

## Why this exists

Venruk dogfoods its own scanner on every PR (`venruk review-pr`, `make check`). Recurring failure modes fall into predictable buckets:

| Bucket | Future use |
|--------|------------|
| **False positives on infra/dogfood paths** | Train FP suppressions · rule tuning · `.venrukignore` suggestions |
| **Test drift after milestone advance** | Detect stale sprint assertions (NE-1…NE-8) |
| **Routing / wiring gaps** | Corpus runners, BFF paths, compose CLI |
| **Workflow / supply chain** | Action pinning, CodeQL upload policy |
| **Architecture law violations** | Import-layer refactors with known fix patterns |

This registry is the **seed dataset** until the learning layer (2031 Amendment A · `FleetPatternAggregator`) ingests real org outcomes.

---

## Mandatory workflow (every PR/CI fix)

**Rule:** Any resolved PR gate, CI failure, dogfood block, or workflow fix **must** append one entry in the **same PR** as the fix.

| Step | Action |
|------|--------|
| 1 | Fix code / tests / workflows |
| 2 | Append learning entry (script below) |
| 3 | `make validate-pr-learning` |
| 4 | Optional: add row to [July index](#july-2026-incident-index-dev-branch) below |

**Enforcement:**

- Cursor rule: `.cursor/rules/pr-issue-learning-dataset.mdc` (always on for agents)
- PR template: `.github/PULL_REQUEST_TEMPLATE.md` checklist
- CI: `make check` runs `validate-pr-learning`; PR workflow runs `check-pr-reminder` when CI-fix paths change

---

## How to append a new entry

### Preferred — helper script

```bash
# Next id (optional preview)
uv run python scripts/engineering/pr_issue_learning.py next-id

# Append (auto id + last_updated)
uv run python scripts/engineering/pr_issue_learning.py append \
  --category ci_dogfood_gate \
  --subsystem "review-pr / ignore" \
  --symptom "review-pr blocked on CC-HDR-004 for Location header" \
  --root-cause "Multiline venruk:ignore not scanned across span" \
  --fix-pattern "Extend IgnoreManager span scan; add inline ignore" \
  --fix-type inline_ignore \
  --files-touched src/venruk/core/ignore.py \
  --commit-refs "$(git rev-parse --short HEAD)" \
  --tags dogfood,review-pr \
  --false-positive \
  --auto-fix-candidate \
  --auto-fix-confidence 0.85 \
  --playbook-if "review-pr + CC-HDR + Location" \
  --playbook-then "multiline ignore span + false positive label"
```

Partial entry from JSON file:

```bash
uv run python scripts/engineering/pr_issue_learning.py append --from-json /tmp/entry.json
```

### Manual — edit JSON

1. Add one object to `entries[]` in [pr_issue_learning_dataset.json](./pr_issue_learning_dataset.json):
   - Use next id: `PR-LRN-YYYY-MM-NNN` (or run `next-id`)
   - Fill required fields (see script `REQUIRED_ENTRY_FIELDS`)
2. If the fix matches an existing playbook row, extend [auto_fix_playbook_summary](./pr_issue_learning_dataset.json) — do not duplicate prose.
3. Optional: link from sprint evidence doc (NE-*_EVIDENCE.md) when gate-related.

**Do not store secrets, customer data, or full CI log dumps** — symptoms and paths only.

---

## Category taxonomy

| Category | Examples |
|----------|----------|
| `ci_lint` | ruff E501/I001/F811 in lint-gate paths |
| `ci_format` | format-check-gate on harness vs corpus samples |
| `ci_test_regression` | Stale NE sprint asserts, scaffold smoke |
| `ci_scanner_recall` | OWASP corpus infra routing |
| `ci_dogfood_gate` | `review-pr` blocked on self-scan FPs |
| `ci_workflow` | GitHub Actions version/upload failures |
| `architecture_import_law` | Dashboard → scanner import violations |
| `architecture_face` | Widget slug / catalog SSOT drift |
| `doc_drift` | Roadmap vs delivered state |
| `platform_gates` | Native engine / P6 gate evidence mismatch |

---

## Fix type taxonomy

| Fix type | When to use |
|----------|-------------|
| `code` | Production logic bug or missing merge |
| `test_update` | Test expectations stale after milestone |
| `config` | ruff.toml, CI path lists, workflow inputs |
| `inline_ignore` | `# venruk:ignore RULE` with justification |
| `venrukignore` | Path-level dogfood suppressions |
| `workflow` | `.github/workflows/*` |
| `doc` | Planning / status docs only |
| `refactor_boundary` | Move import across layer (e.g. dashboard → ecosystem) |

---

## July 2026 incident index (dev branch)

| ID | Summary | Commits |
|----|---------|---------|
| PR-LRN-2026-07-001 | OWASP infra CC-INFRA routing | `906cbbf` |
| PR-LRN-2026-07-002 | Trivy action pin | `906cbbf`, `22e870b` |
| PR-LRN-2026-07-003 | CodeQL upload disabled + v4 | `22e870b` |
| PR-LRN-2026-07-004 | Lint-gate ruff fixes | `22e870b` |
| PR-LRN-2026-07-005 | Rulepack dogfood CRITICAL FPs | `22e870b` |
| PR-LRN-2026-07-006 | CC-HDR-004 Location headers | `22e870b`, `2bebf5e` |
| PR-LRN-2026-07-007 | CC-AI-008 fixer prompt | `2bebf5e` |
| PR-LRN-2026-07-008 | CC-API-006 webhook secret | `2bebf5e` |
| PR-LRN-2026-07-009 | NE-1…NE-6 test sprint drift | `3aa3302` |
| PR-LRN-2026-07-010 | Dashboard import law / rulepack | `3aa3302` |
| PR-LRN-2026-07-011 | Fleet widget slug catalog | `3aa3302` |
| PR-LRN-2026-07-012 | ecosystem `__experimental__` | `3aa3302` |
| PR-LRN-2026-07-013 | Face/Foundation/2031 close-out docs | `906cbbf` |
| PR-LRN-2026-07-014 | CodeQL ingest CLI path | `22e870b` |
| PR-LRN-2026-07-015 | CC-INJ-006 contract plane `__import__` | `9c6a5f0` |
| PR-LRN-2026-07-016 | CC-JS-005 v1-api same-origin fetch | `9d562d3` |
| PR-LRN-2026-07-017 | ruff I001 workspace_service imports | `9d562d3` |
| PR-LRN-2026-07-018 | (see dataset) | — |
| PR-LRN-2026-07-019 | make check devex / phase-6 gate failures | `b73a6dd` |
| PR-LRN-2026-07-020 | P-06 Wave 1 make check / face bundle / import law | `ee16741`, `ebc88e4`, `bfb49f1` |

---

## Link to future learning layer

Planned consumers (see [FACE_FOUNDATION_2031_CLOSEOUT.md](../architecture/05-face(B)/FACE_FOUNDATION_2031_CLOSEOUT.md) Amendment A):

| Consumer | Field mapping |
|----------|---------------|
| **FleetPatternAggregator** | `rule_ids` + outcome `fixed` / `false_positive` / `accepted_risk` per PR-LRN entry |
| **Auto-fix agent** | `fix_pattern` + `auto_fix_playbook_summary` |
| **FP prediction** | `prediction_features` + `false_positive` labels |
| **Tech debt dashboard** | Aggregate by `category` / `subsystem` |

Until Amendment A ships, treat this JSON as **offline training corpus** — append-only, human-reviewed.

---

## Related docs

- [ONBOARDING.md](./ONBOARDING.md) — CI gates (`make check`, lint-gate paths)
- [EXCLUDED_TESTS.md](./EXCLUDED_TESTS.md) — test-gate scope
- [FACE_FOUNDATION_2031_CLOSEOUT.md](../architecture/05-face(B)/FACE_FOUNDATION_2031_CLOSEOUT.md) — Amendment A fleet stats
- [docs/ROADMAP.md](../ROADMAP.md) — active vs completed work
