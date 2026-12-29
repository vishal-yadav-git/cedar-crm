#!/bin/sh
set -e

export DJANGO_ALLOWED_HOSTS="${RENDER_EXTERNAL_HOSTNAME},localhost,127.0.0.1"
export DJANGO_CSRF_TRUSTED_ORIGINS="https://${RENDER_EXTERNAL_HOSTNAME}"

python manage.py migrate --noinput
python manage.py seed_demo

exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers 1