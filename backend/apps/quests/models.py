from django.db import models

from utils.models import TimestampMixin, UUIDMixin


class Quest(UUIDMixin, TimestampMixin):
    GRADE_CHOICES = (
        ("CP", "CP (6-7 ans)"),
        ("CE1", "CE1 (7-8 ans)"),
        ("CE2", "CE2 (8-9 ans)"),
        ("CM1", "CM1 (9 ans)"),
    )

    SUBJECT_CHOICES = (
        ("math", "Mathématiques"),
        ("reading", "Lecture & Écriture"),
        ("mixed", "Mixte"),
    )

    THEME_CHOICES = (
        ("sunburst_jump_rope", "Corde à sauter (soleil)"),
        ("sunburst_thinking", "Mascotte qui réfléchit"),
        ("sunburst_cheering", "Mascotte qui applaudit"),
    )

    STATUS_CHOICES = (
        ("draft", "Brouillon"),
        ("published", "Publié"),
    )

    owner = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="quests",
        db_column="owner_id",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    target_grade = models.CharField(max_length=3, choices=GRADE_CHOICES, default="CP")
    subject = models.CharField(max_length=10, choices=SUBJECT_CHOICES, default="math")
    theme = models.CharField(
        max_length=40, choices=THEME_CHOICES, default="sunburst_jump_rope"
    )
    settings = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    share_pin = models.CharField(max_length=6, blank=True, null=True)
    published_at = models.DateTimeField(null=True, blank=True)
    is_archived = models.BooleanField(default=False)

    class Meta:
        db_table = "quests"
        ordering = ["-updated_at"]  # noqa: RUF012

    def __str__(self):
        return self.title
