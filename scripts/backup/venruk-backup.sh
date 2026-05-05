#!/usr/bin/env bash
# Backup Venruk intelligence store + optional PostgreSQL database.
set -euo pipefail

BACKUP_ROOT="${1:-./backups/venruk-$(date +%Y%m%d-%H%M%S)}"
PROJECT_ROOT="${VENRUK_PROJECT_ROOT:-.}"
mkdir -p "$BACKUP_ROOT"

echo "Backing up Venruk store from $PROJECT_ROOT/.venruk -> $BACKUP_ROOT/store"
if [[ -d "$PROJECT_ROOT/.venruk" ]]; then
  tar -czf "$BACKUP_ROOT/store.tar.gz" -C "$PROJECT_ROOT" .venruk
else
  echo "WARN: no .venruk directory at $PROJECT_ROOT"
fi

if [[ -n "${SUPABASE_DB_URL:-}" ]]; then
  echo "Dumping PostgreSQL database..."
  pg_dump "$SUPABASE_DB_URL" -Fc -f "$BACKUP_ROOT/venruk-db.dump"
fi

cat > "$BACKUP_ROOT/manifest.json" <<EOF
{"timestamp":"$(date -Iseconds)","project_root":"$PROJECT_ROOT","components":["store","postgres"]}
EOF

echo "Backup complete: $BACKUP_ROOT"
