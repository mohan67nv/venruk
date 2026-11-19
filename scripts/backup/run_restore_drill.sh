#!/usr/bin/env bash
# P-07 — filesystem store restore drill (staging proof, no Postgres required).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORKDIR="$(mktemp -d)"
trap 'rm -rf "$WORKDIR"' EXIT

PROJECT="$WORKDIR/project"
BACKUP="$WORKDIR/backup"
mkdir -p "$PROJECT/.venruk/store"
echo "drill-ok" > "$PROJECT/.venruk/store/restore-drill.marker"

VENRUK_PROJECT_ROOT="$PROJECT" bash "$ROOT/scripts/backup/venruk-backup.sh" "$BACKUP"
test -f "$BACKUP/store.tar.gz"
test -f "$BACKUP/manifest.json"

rm -rf "$PROJECT/.venruk"
VENRUK_PROJECT_ROOT="$PROJECT" bash "$ROOT/scripts/backup/venruk-restore.sh" "$BACKUP"
test -f "$PROJECT/.venruk/store/restore-drill.marker"

echo "Restore drill OK: store round-trip verified"
