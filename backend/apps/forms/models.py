from django.db import models

from utils.models import TimestampMixin, UUIDMixin


class Form(UUIDMixin, TimestampMixin):
    owner = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="forms",
        db_column="owner_id",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    is_archived = models.BooleanField(default=False)

    class Meta:
        db_table = "forms"
        ordering = ["-updated_at"]  # noqa: RUF012

    def __str__(self):
        return self.title

    def get_versions_count(self):
        return self.versions.count()


class FormVersion(UUIDMixin, TimestampMixin):
    STATUS_CHOICES = (
        ("draft", "Draft"),
        ("validated", "Validated"),
        ("published", "Published"),
    )

    form = models.ForeignKey(
        Form,
        on_delete=models.CASCADE,
        related_name="versions",
        db_column="form_id",
    )
    version_number = models.PositiveIntegerField()
    schema_snapshot = models.JSONField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    validated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "form_versions"
        ordering = ["-version_number"]  # noqa: RUF012
        unique_together = ("form", "version_number")

    def __str__(self):
        return f"{self.form.title} v{self.version_number}"

    def save(self, *args, **kwargs):
        if not self.version_number:
            max_version = FormVersion.objects.filter(form=self.form).aggregate(
                models.Max("version_number")
            )["version_number__max"]
            self.version_number = (max_version or 0) + 1
        super().save(*args, **kwargs)


class Question(UUIDMixin, TimestampMixin):
    TYPE_CHOICES = (
        ("integer", "Integer"),
        ("decimal", "Decimal"),
        ("single_choice", "Single Choice"),
        ("multiple_choice", "Multiple Choice"),
        ("short_text", "Short Text"),
        ("long_text", "Long Text"),
    )

    form_version = models.ForeignKey(
        FormVersion,
        on_delete=models.CASCADE,
        related_name="questions",
        db_column="form_version_id",
    )
    order_index = models.PositiveIntegerField(default=0)
    question_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    title = models.CharField(max_length=255, blank=True, default="")
    label = models.TextField(blank=True, default="")
    is_required = models.BooleanField(default=False)
    extra_config = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "questions"
        ordering = ["order_index"]  # noqa: RUF012

    def __str__(self):
        return f"{self.title} ({self.question_type})"


class Choice(UUIDMixin, TimestampMixin):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="choices",
        db_column="question_id",
    )
    order_index = models.PositiveIntegerField(default=0)
    label = models.CharField(max_length=255)
    value = models.CharField(max_length=255)

    class Meta:
        db_table = "choices"
        ordering = ["order_index"]  # noqa: RUF012

    def __str__(self):
        return self.label
