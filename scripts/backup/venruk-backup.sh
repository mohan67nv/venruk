#!/usr/bin/env bash
# Backup Venruk intelligence store + optional PostgreSQL database.
set -euo pipefail

BACKUP_ROOT="${1:-./backups/venruk-$(date +%Y%m%d-%H%M%S)}"
PROJECT_ROOT="${VENRUK_PROJECT_ROOT:-.}"
DB_URL="${DATABASE_URL:-${SUPABASE_DB_URL:-}}"
mkdir -p "$BACKUP_ROOT"

echo "Backing up Venruk store from $PROJECT_ROOT/.venruk -> $BACKUP_ROOT/store"
if [[ -d "$PROJECT_ROOT/.venruk" ]]; then
  tar -czf "$BACKUP_ROOT/store.tar.gz" -C "$PROJECT_ROOT" .venruk
else
  echo "WARN: no .venruk directory at $PROJECT_ROOT"
fi

if [[ -n "$DB_URL" ]]; then
  echo "Dumping PostgreSQL database..."
  pg_dump "$DB_URL" -Fc -f "$BACKUP_ROOT/venruk-db.dump"
fi

if [[ -n "${VENRUK_BACKUP_S3_URI:-}" ]]; then
  echo "Uploading backup to $VENRUK_BACKUP_S3_URI"
  aws s3 sync "$BACKUP_ROOT" "$VENRUK_BACKUP_S3_URI/$(basename "$BACKUP_ROOT")/" || \
    echo "WARN: S3 upload failed (optional step)"
fi

cat > "$BACKUP_ROOT/manifest.json" <<EOF
{"timestamp":"$(date -Iseconds)","project_root":"$PROJECT_ROOT","components":["store","postgres"],"database_configured":$([[ -n "$DB_URL" ]] && echo true || echo false)}
EOF

echo "Backup complete: $BACKUP_ROOT"
