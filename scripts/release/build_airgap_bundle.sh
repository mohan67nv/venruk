#!/usr/bin/env bash
# P-07 — build offline air-gap release bundle (Helm + ops scripts + manifest).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="${1:-$ROOT/dist/airgap/venruk-airgap-$(date +%Y%m%d)}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$OUT"
BUNDLE_ROOT="$STAGE/venruk-airgap"
mkdir -p "$BUNDLE_ROOT"

copy_tree() {
  local src="$1"
  local dest="$2"
  mkdir -p "$dest"
  cp -a "$ROOT/$src/." "$dest/"
}

copy_tree deploy/helm/venruk "$BUNDLE_ROOT/deploy/helm/venruk"
copy_tree deploy/observability "$BUNDLE_ROOT/deploy/observability"
copy_tree scripts/backup "$BUNDLE_ROOT/scripts/backup"
mkdir -p "$BUNDLE_ROOT/docs/operations"
cp "$ROOT/docs/operations/DR_RUNBOOK.md" "$BUNDLE_ROOT/docs/operations/"
cp "$ROOT/docs/enterprise/air-gapped.md" "$BUNDLE_ROOT/docs/enterprise-air-gapped.md"

cat > "$BUNDLE_ROOT/BUNDLE_README.md" <<'EOF'
# Venruk air-gap bundle

Offline deploy artifacts: Helm chart, observability pack, backup/restore scripts.

1. Load container image from your registry mirror (not included in this tarball).
2. `helm upgrade --install venruk deploy/helm/venruk -f deploy/helm/venruk/values-production.yaml`
3. Import Grafana dashboard from `deploy/observability/grafana/`
4. Verify backup drill: `scripts/backup/run_restore_drill.sh`

See docs/enterprise-air-gapped.md for AI/store configuration.
EOF

(
  cd "$BUNDLE_ROOT"
  find . -type f ! -name 'CHECKSUMS.sha256' | sort | while read -r file; do
    sha256sum "${file#./}"
  done
) > "$BUNDLE_ROOT/CHECKSUMS.sha256"

python3 - <<PY
import json
from pathlib import Path
root = Path("$BUNDLE_ROOT")
files = sorted(str(p.relative_to(root)).replace("\\\\", "/") for p in root.rglob("*") if p.is_file())
manifest = {
    "schema": "venruk-airgap-bundle/1.0",
    "files": files,
    "checksums": "CHECKSUMS.sha256",
}
(root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\\n", encoding="utf-8")
PY

tar -czf "$OUT/venruk-airgap-bundle.tar.gz" -C "$STAGE" venruk-airgap
echo "Air-gap bundle: $OUT/venruk-airgap-bundle.tar.gz"
