# False-Positive Review Protocol (MRP-04 / P2-S3)

**Finding:** P2-G2-03  
**Status:** Wave A baseline  
**Date:** 2026-06-27

## Panel

- Minimum **3 reviewers** (security engineer, platform engineer, developer advocate)
- Reviewers must not be authors of the finding rule under review

## Sample

1. Run native + composed scans on shared OWASP corpus (`tests/benchmark/scanner/`).
2. Sample **50 findings** stratified by severity and scanner (`sast`, `secrets`, `external-*`).
3. Each reviewer labels: **TP**, **FP**, or **uncertain**.

## Metrics

| Metric | Definition |
|---|---|
| Precision | TP / (TP + FP) |
| Recall | Covered by `test_recall_gate.py` on manifest |
| Composed uplift | Extra TP from `--with` runners vs native-only |

## Sign-off

- Precision documented per tool in benchmark evidence folder
- Disagreements (>1 reviewer uncertain) logged in decision log
- GATE-A1 uses **native recall ≥60%** OR **composed recall ≥80%**

## Wave A note

Full 50-finding panel run is scheduled for P2-S5 composed benchmark; protocol is frozen in MRP-04 for repeatability.
