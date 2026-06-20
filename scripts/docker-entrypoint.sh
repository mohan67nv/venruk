#!/bin/sh
set -e

if [ -n "${DATABASE_URL:-}" ] || [ -n "${SUPABASE_DB_URL:-}" ]; then
  echo "venruk-entrypoint: applying Alembic migrations..."
  alembic upgrade head
fi

exec "$@"
