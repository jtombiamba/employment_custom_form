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


class Challenge(UUIDMixin, TimestampMixin):
    SUBJECT_CHOICES = (
        ("math", "Mathématiques"),
        ("reading", "Lecture & Écriture"),
    )

    INPUT_TYPE_CHOICES = (
        ("handwriting_pad", "Ardoise d'écriture"),
        ("number_pad", "Clavier numérique"),
        ("multiple_choice", "Choix multiple"),
    )

    RECOGNITION_MODE_CHOICES = (
        ("numeric_digit", "Chiffre"),
        ("word_text", "Mot"),
        ("option", "Option"),
    )

    quest = models.ForeignKey(
        Quest,
        on_delete=models.CASCADE,
        related_name="challenges",
        db_column="quest_id",
    )
    order_index = models.PositiveIntegerField(default=0)
    subject = models.CharField(max_length=10, choices=SUBJECT_CHOICES, default="math")
    topic = models.CharField(max_length=100, blank=True, default="")
    input_type = models.CharField(
        max_length=20, choices=INPUT_TYPE_CHOICES, default="multiple_choice"
    )
    display_text = models.TextField(blank=True, default="")
    spoken_text = models.TextField(blank=True, default="")
    audio_url = models.CharField(max_length=255, blank=True, default="")
    hint_text = models.TextField(blank=True, default="")
    expected_answer = models.CharField(max_length=255, blank=True, default="")
    accepted_aliases = models.JSONField(default=list, blank=True)
    recognition_mode = models.CharField(
        max_length=20, choices=RECOGNITION_MODE_CHOICES, default="numeric_digit"
    )
    points = models.PositiveIntegerField(default=15)

    class Meta:
        db_table = "challenges"
        ordering = ["order_index"]  # noqa: RUF012

    def __str__(self):
        return f"{self.topic or self.display_text[:30]} ({self.input_type})"


class ChallengeOption(UUIDMixin, TimestampMixin):
    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name="options",
        db_column="challenge_id",
    )
    order_index = models.PositiveIntegerField(default=0)
    label = models.CharField(max_length=255)
    value = models.CharField(max_length=255)
    icon = models.CharField(max_length=50, blank=True, default="")

    class Meta:
        db_table = "challenge_options"
        ordering = ["order_index"]  # noqa: RUF012

    def __str__(self):
        return self.label
