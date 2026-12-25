import random

from django.db import models

from utils.models import TimestampMixin, UUIDMixin


class Quest(UUIDMixin, TimestampMixin):
    GRADE_CHOICES = (
        ("CP", "CP (6-7 ans)"),
        ("CE1", "CE1 (7-8 ans)"),
        ("CE2", "CE2 (8-9 ans)"),
        ("CM1", "CM1 (9 ans)"),
        ("CM2", "CM2 (10 ans)"),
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
    published_at = models.DateTimeField(null=True, blank=True)
    is_archived = models.BooleanField(default=False)

    class Meta:
        db_table = "quests"
        ordering = ["-created_at"]  # noqa: RUF012

    def __str__(self):
        return self.title


class QuestVersion(UUIDMixin, TimestampMixin):
    STATUS_CHOICES = (
        ("draft", "Brouillon"),
        ("published", "Publié"),
        ("archived", "Archivé"),
    )

    quest = models.ForeignKey(
        Quest,
        on_delete=models.CASCADE,
        related_name="versions",
        db_column="quest_id",
    )
    version_number = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "quest_versions"
        ordering = ["-version_number"]  # noqa: RUF012
        unique_together = ("quest", "version_number")

    def __str__(self):
        return f"{self.quest.title} v{self.version_number}"

    def save(self, *args, **kwargs):
        if not self.version_number:
            max_version = QuestVersion.objects.filter(quest=self.quest).aggregate(
                models.Max("version_number")
            )["version_number__max"]
            self.version_number = (max_version or 0) + 1
        super().save(*args, **kwargs)


class QuestShareLink(UUIDMixin, TimestampMixin):
    """A per-child access link to a published quest version.

    Each child gets their own 6-digit ``pin`` (same public URL format), so the
    link itself carries the child's identity. Links are revoked (deleted) when
    the version is re-published.
    """

    quest_version = models.ForeignKey(
        QuestVersion,
        on_delete=models.CASCADE,
        related_name="share_links",
        db_column="quest_version_id",
    )
    child = models.ForeignKey(
        "accounts.Child",
        on_delete=models.CASCADE,
        related_name="quest_links",
        db_column="child_id",
    )
    pin = models.CharField(max_length=6, unique=True)

    class Meta:
        db_table = "quest_share_links"
        ordering = ["created_at"]  # noqa: RUF012

    def __str__(self):
        return f"{self.child.name} → {self.pin}"

    @staticmethod
    def _generate_unique_pin():
        while True:
            pin = f"{random.randint(100000, 999999)}"
            if not QuestShareLink.objects.filter(pin=pin).exists():
                return pin


class Challenge(UUIDMixin, TimestampMixin):
    SUBJECT_CHOICES = (
        ("math", "Mathématiques"),
        ("reading", "Lecture & Écriture"),
    )

    INPUT_TYPE_CHOICES = (
        ("handwriting_pad", "Ardoise d'écriture"),
        ("number_pad", "Clavier numérique"),
        ("multiple_choice", "Choix multiple"),
        ("dictee", "Dictée"),
    )

    RECOGNITION_MODE_CHOICES = (
        ("numeric_digit", "Chiffre"),
        ("word_text", "Mot"),
        ("option", "Option"),
    )

    AUDIO_STATUS_CHOICES = (
        ("pending", "En attente"),
        ("ready", "Prêt"),
        ("skipped", "Ignoré"),
        ("failed", "Échoué"),
    )

    quest_version = models.ForeignKey(
        QuestVersion,
        on_delete=models.CASCADE,
        related_name="challenges",
        db_column="quest_version_id",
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
    audio_status = models.CharField(
        max_length=10, choices=AUDIO_STATUS_CHOICES, default="pending"
    )
    hint_text = models.TextField(blank=True, default="")
    hint_audio_url = models.CharField(max_length=255, blank=True, default="")
    show_letter_boxes = models.BooleanField(default=False)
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


class Playthrough(UUIDMixin, TimestampMixin):
    STATUS_CHOICES = (
        ("in_progress", "En cours"),
        ("completed", "Terminé"),
    )

    quest = models.ForeignKey(
        Quest,
        on_delete=models.CASCADE,
        related_name="playthroughs",
        db_column="quest_id",
    )
    quest_version = models.ForeignKey(
        QuestVersion,
        on_delete=models.CASCADE,
        related_name="playthroughs",
        db_column="quest_version_id",
        null=True,
        blank=True,
    )
    child_name = models.CharField(max_length=100, blank=True, default="")
    child = models.ForeignKey(
        "accounts.Child",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="playthroughs",
        db_column="child_id",
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="in_progress"
    )
    score = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "playthroughs"
        ordering = ["-created_at"]  # noqa: RUF012

    def __str__(self):
        return f"{self.quest.title} ({self.status})"


class TokenUsage(UUIDMixin, TimestampMixin):
    """Token/character usage of a single AI call.

    Linked to the challenge that triggered it when applicable (TTS narration /
    hint). Text generation calls are not tied to a challenge yet, so ``challenge``
    stays ``null`` for them. ``estimated_chars`` records the source text length
    when the provider bills per character (TTS) and no token count is returned.
    """

    CAPABILITY_CHOICES = (
        ("text", "Text generation"),
        ("vision", "Vision recognition"),
        ("tts", "Text-to-speech"),
    )

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name="token_usages",
        db_column="challenge_id",
        null=True,
        blank=True,
    )
    owner = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="token_usages",
        db_column="owner_id",
        null=True,
        blank=True,
    )
    capability = models.CharField(max_length=10, choices=CAPABILITY_CHOICES)
    provider = models.CharField(max_length=20)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    estimated_chars = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "token_usages"
        ordering = ["created_at"]  # noqa: RUF012

    def __str__(self):
        return f"{self.capability} ({self.total_tokens} tokens)"


class Attempt(UUIDMixin, TimestampMixin):
    playthrough = models.ForeignKey(
        Playthrough,
        on_delete=models.CASCADE,
        related_name="attempts",
        db_column="playthrough_id",
    )
    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name="attempts",
        db_column="challenge_id",
    )
    is_correct = models.BooleanField(default=False)
    answered_value = models.TextField(blank=True, default="")
    image_key = models.CharField(max_length=255, blank=True, default="")
    points_awarded = models.PositiveIntegerField(default=0)
    retry_count = models.PositiveIntegerField(default=0)
    time_spent_ms = models.PositiveIntegerField(default=0)
    skipped = models.BooleanField(default=False)

    class Meta:
        db_table = "attempts"
        ordering = ["created_at"]  # noqa: RUF012

    def __str__(self):
        if self.skipped:
            return f"{self.challenge} -> skipped"
        return f"{self.challenge} -> {'correct' if self.is_correct else 'wrong'}"
