import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

# Beat schedule
from .celery_beat_schedule import beat_schedule  # noqa: E402

app.conf.beat_schedule = beat_schedule
