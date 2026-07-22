#!/usr/bin/env bash
# P-07 Wave 4 — generate CycloneDX SBOM for release evidence.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="${1:-$ROOT/dist/release/sbom.json}"

mkdir -p "$(dirname "$OUT")"
cd "$ROOT"
uv run venruk sbom export . --output "$OUT" --format cyclonedx

python3 - <<PY
import json
from pathlib import Path
path = Path("$OUT")
payload = json.loads(path.read_text(encoding="utf-8"))
assert payload, "SBOM empty"
components = payload.get("components") or payload.get("packages") or []
print(f"SBOM OK: {len(components)} components -> {path}")
PY
