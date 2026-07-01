#!/usr/bin/env bash
# Restore Venruk intelligence store + optional PostgreSQL database from backup dir.
set -euo pipefail

BACKUP_DIR="${1:?Usage: venruk-restore.sh <backup-dir>}"
PROJECT_ROOT="${VENRUK_PROJECT_ROOT:-.}"
DB_URL="${DATABASE_URL:-${SUPABASE_DB_URL:-}}"

if [[ ! -d "$BACKUP_DIR" ]]; then
  echo "ERROR: backup directory not found: $BACKUP_DIR"
  exit 1
fi

if [[ -f "$BACKUP_DIR/store.tar.gz" ]]; then
  echo "Restoring store to $PROJECT_ROOT"
  tar -xzf "$BACKUP_DIR/store.tar.gz" -C "$PROJECT_ROOT"
fi

if [[ -f "$BACKUP_DIR/venruk-db.dump" ]]; then
  if [[ -z "$DB_URL" ]]; then
    echo "ERROR: DATABASE_URL or SUPABASE_DB_URL required to restore database dump"
    exit 1
  fi
  echo "Restoring PostgreSQL database..."
  pg_restore --clean --if-exists --no-owner -d "$DB_URL" "$BACKUP_DIR/venruk-db.dump"
fi

echo "Restore complete from $BACKUP_DIR"
