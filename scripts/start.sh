#!/bin/sh
set -eu

if [ -z "${DATABASE_URL:-}" ]; then
  echo "DATABASE_URL is required in production" >&2
  exit 1
fi

echo "Applying database migrations"
python -m alembic upgrade head
echo "Seeding immutable catalogue records"
python -m backend.seed

exec python -m uvicorn backend.app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-8000}" \
  --proxy-headers \
  --forwarded-allow-ips="*"
