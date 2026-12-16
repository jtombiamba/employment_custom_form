from celery.schedules import crontab

# Celery Beat periodic tasks

beat_schedule = {
    # Expire old tokens every hour
    "expire-old-tokens": {
        "task": "apps.responses.tasks.expire_old_tokens",
        "schedule": crontab(minute=0),  # Every hour
    },
    # Dispatch durable jobs every 10 seconds
    "run-due-jobs": {
        "task": "apps.jobs.tasks.run_due_jobs",
        "schedule": 10.0,
    },
    # Recover jobs stuck in "processing" (worker crash) every minute
    "reap-stuck-jobs": {
        "task": "apps.jobs.tasks.reap_stuck_jobs",
        "schedule": 60.0,
    },
}
