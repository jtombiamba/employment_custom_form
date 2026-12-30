from django.db import models

from utils.models import TimestampMixin, UUIDMixin


class CurriculumDocument(UUIDMixin, TimestampMixin):
    """A source document of the official curriculum (PDF link + metadata)."""

    CYCLE_CHOICES = (
        ("cycle 1", "Cycle 1"),
        ("cycle 2", "Cycle 2"),
        ("cycle 3", "Cycle 3"),
    )

    STATUS_CHOICES = (
        ("pending", "En attente"),
        ("parsed", "Analysé"),
        ("failed", "Échec"),
    )

    source_url = models.URLField(max_length=500, unique=True)
    title = models.CharField(max_length=255)
    cycle = models.CharField(max_length=10, choices=CYCLE_CHOICES)
    discipline = models.CharField(max_length=100, blank=True, default="")
    texte_officiel = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    error = models.TextField(blank=True, default="")

    class Meta:
        db_table = "curriculum_documents"
        ordering = ["title"]  # noqa: RUF012

    def __str__(self):
        return self.title


class CurriculumChunk(UUIDMixin, TimestampMixin):
    """One embedded passage of a source document."""

    document = models.ForeignKey(
        CurriculumDocument,
        on_delete=models.CASCADE,
        related_name="chunks",
        db_column="document_id",
    )
    cycle = models.CharField(max_length=10, choices=CurriculumDocument.CYCLE_CHOICES)
    discipline = models.CharField(max_length=100, blank=True, default="")
    index = models.PositiveIntegerField()
    text = models.TextField()
    embedding = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "curriculum_chunks"
        ordering = ["document_id", "index"]  # noqa: RUF012
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=["document", "index"], name="uniq_curriculum_chunk_doc_index"
            ),
        ]

    def __str__(self):
        return f"{self.document_id}#{self.index}"
