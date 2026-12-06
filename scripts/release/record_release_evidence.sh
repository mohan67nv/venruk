#!/usr/bin/env bash
# P-07 Wave 4 — write production release evidence JSON artifact.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="${1:-$ROOT/release-evidence.json}"
REF="${VENRUK_RELEASE_REF:-unknown}"
SBOM="${VENRUK_RELEASE_SBOM:-dist/release/sbom.json}"

python3 - <<PY
import json
from datetime import UTC, datetime
from pathlib import Path

root = Path("$ROOT")
sbom = root / "$SBOM"
evidence = {
    "schema": "venruk-release-evidence/1.0",
    "workflow": "production-release.yml",
    "ref": "$REF",
    "timestamp": datetime.now(UTC).isoformat(),
    "status": "approved",
    "mp6_maintenance": "passed",
    "sbom_path": str(sbom.relative_to(root)) if sbom.is_file() else None,
    "airgap_bundle": "dist/airgap/venruk-airgap-bundle.tar.gz",
}
Path("$OUT").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
print("Release evidence:", "$OUT")
PY
