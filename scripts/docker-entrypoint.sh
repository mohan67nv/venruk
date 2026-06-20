#!/bin/sh
set -e

if [ -n "${DATABASE_URL:-}" ] || [ -n "${SUPABASE_DB_URL:-}" ]; then
  echo "venruk-entrypoint: applying Alembic migrations..."
  alembic upgrade head
fi

python - <<'PY'
from venruk.utils.logger import setup_logging
setup_logging(json_output=True)
PY

exec "$@"
