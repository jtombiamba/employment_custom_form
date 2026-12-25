from django.core.management.base import BaseCommand

from apps.aisettings import repositories


class Command(BaseCommand):
    help = "Mirror all enabled runtime model overrides to Redis."

    def handle(self, *args, **options):
        repositories.sync_runtime_models_to_redis()
        self.stdout.write(
            self.style.SUCCESS("Runtime model overrides synced to Redis.")
        )
