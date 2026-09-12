#!/bin/sh
set -eu

python -c "from db import init_db, init_pool, wait_for_db; wait_for_db(); init_pool(); init_db()"

exec gunicorn \
  --bind 0.0.0.0:5000 \
  --workers "${GUNICORN_WORKERS:-2}" \
  --threads "${GUNICORN_THREADS:-4}" \
  --timeout "${GUNICORN_TIMEOUT:-60}" \
  --access-logfile - \
  --error-logfile - \
  app:app
