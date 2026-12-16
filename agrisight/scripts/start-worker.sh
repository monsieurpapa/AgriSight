#!/bin/sh
# Celery worker for report generation and satellite processing tasks.
set -e
# --beat runs the CELERY_BEAT_SCHEDULE (weekly Sentinel-2 ingestion and NDVI
# baselines, monthly rainfall baselines) inside this worker. Keep the worker at a
# single replica: two replicas would each run the schedule.
exec celery -A agrisight worker --beat --schedule /tmp/celerybeat-schedule \
  --loglevel=INFO --concurrency "${CELERY_CONCURRENCY:-2}"
