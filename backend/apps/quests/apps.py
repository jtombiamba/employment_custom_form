from django.apps import AppConfig


class QuestsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.quests"
    verbose_name = "Quests"

    def ready(self):
        from apps.quests import tasks  # noqa: F401
