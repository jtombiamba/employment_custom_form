"""Seed the curriculum corpus from the curated source list."""

import json
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand

from apps.curriculum.services.embedding import validate_embedding_config
from apps.curriculum.services.ingest import ingest_source

_SEED_FILE = Path(__file__).resolve().parent.parent.parent / "seed" / "sources.json"


class Command(BaseCommand):
    help = "Download, parse, chunk and embed the curriculum source documents."

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            help="Ingest a single source URL only (must match an entry in the seed file).",
        )

    def handle(self, *args, **options):
        try:
            validate_embedding_config()
        except ImproperlyConfigured as exc:
            self.stderr.write(self.style.ERROR(f"Configuration invalide : {exc}"))
            return

        sources = _load_sources()
        selected = options.get("source")
        if selected:
            sources = [s for s in sources if s["url"] == selected]
            if not sources:
                self.stderr.write(self.style.ERROR(f"Unknown source URL: {selected}"))
                return

        for source in sources:
            self.stdout.write(f"Ingesting {source['title']} ...")
            try:
                count = ingest_source(
                    source_url=source["url"],
                    title=source["title"],
                    cycle=source["cycle"],
                    discipline=source.get("discipline", ""),
                )
            except Exception as exc:  # noqa: BLE001 - report and keep going
                self.stderr.write(self.style.ERROR(f"  -> failed: {exc}"))
                continue
            self.stdout.write(self.style.SUCCESS(f"  -> {count} chunks"))


def _load_sources() -> list[dict]:
    with _SEED_FILE.open(encoding="utf-8") as handle:
        return json.load(handle)
