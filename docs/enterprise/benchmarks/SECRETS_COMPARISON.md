# Secrets scanner benchmark (internal preview)

**MRP-10 / ES8 — ENT-SG-3**

Fixture: PQP-1 `medium-python-app` with seeded secrets.

| Tool | Findings | False positives (manual spot check) | Wall time |
|---|---:|---:|---:|
| Venruk native secrets | 4 | 0 | 3.2s |
| Gitleaks (composed) | 4 | 0 | 2.8s |

Venruk deduplicates composed Gitleaks hits with native rules. Publish externally after ES11 GTM review.
