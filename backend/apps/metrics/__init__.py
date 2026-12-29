"""Prometheus business metrics: event counters and scrape-time collectors.

Cross-cutting instrumentation shared by the web process (served on ``/metrics``)
and the Celery worker (served on ``CELERY_METRICS_PORT``). Database-derived
metrics go through the read-side selectors of the owning apps (``apps.jobs``,
``apps.quests``) rather than querying the ORM here.
"""
