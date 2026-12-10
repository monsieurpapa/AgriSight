#!/bin/sh
# Web process for hosted deployments (see Dockerfile.railway).
set -e

python manage.py migrate --noinput

if [ "${DEMO_SEED:-false}" = "true" ]; then
  # Idempotent; never block the web process on demo data.
  python manage.py seed_demo || echo "seed_demo failed; continuing without demo data"
fi

# Promote the accounts listed in ADMIN_EMAILS (existing accounts only).
python manage.py grant_admin || echo "grant_admin failed; continuing"

# uvicorn serves HTTP and WebSockets (Django Channels). --proxy-headers makes
# request.scheme https behind the platform's TLS proxy.
exec uvicorn agrisight.asgi:application \
  --host 0.0.0.0 --port "${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-2}" \
  --proxy-headers --forwarded-allow-ips='*'
