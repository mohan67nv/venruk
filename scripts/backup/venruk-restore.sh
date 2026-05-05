#!/usr/bin/env bash
# Restore Venruk intelligence store + optional PostgreSQL database from backup dir.
set -euo pipefail

BACKUP_DIR="${1:?Usage: venruk-restore.sh <backup-dir>}"
PROJECT_ROOT="${VENRUK_PROJECT_ROOT:-.}"

if [[ ! -d "$BACKUP_DIR" ]]; then
  echo "ERROR: backup directory not found: $BACKUP_DIR"
  exit 1
fi

if [[ -f "$BACKUP_DIR/store.tar.gz" ]]; then
  echo "Restoring store to $PROJECT_ROOT"
  tar -xzf "$BACKUP_DIR/store.tar.gz" -C "$PROJECT_ROOT"
fi

if [[ -f "$BACKUP_DIR/venruk-db.dump" && -n "${SUPABASE_DB_URL:-}" ]]; then
  echo "Restoring PostgreSQL database..."
  pg_restore --clean --if-exists -d "$SUPABASE_DB_URL" "$BACKUP_DIR/venruk-db.dump" || true
fi

echo "Restore complete from $BACKUP_DIR"
