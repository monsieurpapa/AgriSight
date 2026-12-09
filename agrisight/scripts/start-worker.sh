#!/bin/sh
# Celery worker for report generation and satellite processing tasks.
set -e
exec celery -A agrisight worker --loglevel=INFO --concurrency "${CELERY_CONCURRENCY:-2}"
