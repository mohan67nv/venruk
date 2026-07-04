## Summary

<!-- What changed and why -->

## Test plan

- [ ] `make check` (or relevant gates)
- [ ] Manual verification (if applicable)

## PR / CI learning (required when fixing gates)

If this PR fixes a **CI failure**, **PR gate block**, **dogfood scanner finding**, or **workflow issue**:

- [ ] Appended an entry to `docs/engineering/pr_issue_learning_dataset.json`
- [ ] Ran `make validate-pr-learning`
- [ ] Updated [PR_ISSUE_LEARNING_REGISTRY.md](docs/engineering/PR_ISSUE_LEARNING_REGISTRY.md) incident table if needed

Helper:

```bash
uv run python scripts/engineering/pr_issue_learning.py append \
  --category ci_dogfood_gate \
  --subsystem "..." \
  --symptom "..." \
  --root-cause "..." \
  --fix-pattern "..." \
  --fix-type code \
  --files-touched path/to/file \
  --commit-refs "$(git rev-parse --short HEAD)"
```
