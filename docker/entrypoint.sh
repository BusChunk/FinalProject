#!/usr/bin/env sh
set -eu

python manage.py migrate --noinput

if [ "${SEED_DEMO:-false}" = "true" ]; then
    python manage.py seed_demo
fi

exec gunicorn config.wsgi:application --bind 0.0.0.0:8000
