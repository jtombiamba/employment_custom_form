import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

from config.tracing import init_tracing

init_tracing("kids-learning-game-worker")

# Beat schedule
from config.celery_beat_schedule import beat_schedule

app.conf.beat_schedule = beat_schedule
