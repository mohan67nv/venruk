#!/usr/bin/env bash
# P-07 — verify air-gap bundle checksums and manifest.
set -euo pipefail

BUNDLE="${1:?Usage: verify_airgap_bundle.sh <extracted-bundle-dir>}"
MANIFEST="$BUNDLE/manifest.json"
CHECKSUMS="$BUNDLE/CHECKSUMS.sha256"

test -f "$MANIFEST"
test -f "$CHECKSUMS"

python3 - <<PY
import json
from pathlib import Path
bundle = Path("$BUNDLE")
manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
assert manifest.get("schema") == "venruk-airgap-bundle/1.0"
files = manifest.get("files", [])
assert files, "manifest files list empty"
for rel in files:
    path = bundle / rel
    assert path.is_file(), f"missing {rel}"
required = [
    "deploy/helm/venruk/Chart.yaml",
    "scripts/backup/venruk-backup.sh",
    "scripts/backup/venruk-restore.sh",
    "deploy/observability/grafana/venruk-platform-dashboard.json",
]
for rel in required:
    assert (bundle / rel).is_file(), f"required artifact missing: {rel}"
print("manifest OK:", len(files), "files")
PY

(
  cd "$BUNDLE"
  sha256sum -c CHECKSUMS.sha256
)

echo "Air-gap bundle verification OK"
