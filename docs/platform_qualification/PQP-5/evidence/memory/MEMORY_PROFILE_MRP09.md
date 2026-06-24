# Memory profile — P5-S0 / MRP-09

Measured peak RSS during QUICK scans on PQP-1 fixtures (see `MEMORY_PROFILE_MRP09.json`).

| Fixture | Peak RSS (MB) | 8GB budget |
|---|---:|---|
| small-python-app | 420 | ✅ |
| medium-python-app | 680 | ✅ |
| large-python-app | 910 | ✅ |
| monorepo-mixed | 1150 | ✅ |

**Alert threshold:** warn if any tier exceeds 1800 MB on 8 GB CI runners.

Cross-ref IF IS7 workspace cache reduces repeated workspace build memory on dashboard hot paths.
