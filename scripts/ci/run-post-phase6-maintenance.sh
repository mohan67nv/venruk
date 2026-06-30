#!/usr/bin/env bash
# Post-Phase-6 maintenance gate — run on every production release (MP6-1 … MP6-4).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

EVIDENCE_DIR="docs/architecture/03-integration/post_phase6/evidence"
mkdir -p "$EVIDENCE_DIR"

echo "=== Post-Phase-6 maintenance gate (MP6-1 … MP6-4) ==="

MP6_TESTS=(
  tests/unit/platform/test_post_phase6_maintenance_mp6_1.py
  tests/unit/platform/test_gtm_design_partners_mp6_2.py
  tests/unit/platform/test_gtm_production_readiness_mp6_3.py
  tests/unit/platform/test_post_phase6_signoff_mp6_4.py
)

python -m pytest "${MP6_TESTS[@]}" -q --tb=short

python - <<'PY'
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from venruk.platform.gtm_scale_out import build_post_phase6_signoff
from venruk.platform.post_phase6_maintenance import verify_frozen_baseline

root = Path(".")
maintenance = verify_frozen_baseline(repo_root=root)
signoff = build_post_phase6_signoff(repo_root=root)

report = {
    "schema": "release-maintenance/1.0",
    "generated_at": datetime.now(UTC).isoformat(),
    "release_ref": os.environ.get("VENRUK_RELEASE_REF", "local"),
    "maintenance": maintenance,
    "signoff": signoff,
    "status": "passed" if maintenance["status"] == "passed" and signoff["status"] == "passed" else "failed",
}
out = Path("docs/architecture/03-integration/post_phase6/evidence/release-maintenance-report.json")
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps({"status": report["status"], "procurement_score": signoff.get("procurement_score_frozen")}, indent=2))
if report["status"] != "passed":
    raise SystemExit("Post-Phase-6 maintenance gate FAILED")
PY

echo "Post-Phase-6 maintenance gate PASSED"
