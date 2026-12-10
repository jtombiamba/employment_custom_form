from celery.schedules import crontab

# Celery Beat periodic tasks

beat_schedule = {
    # Expire old tokens every hour
    "expire-old-tokens": {
        "task": "apps.responses.tasks.expire_old_tokens",
        "schedule": crontab(minute=0),  # Every hour
    },
}
