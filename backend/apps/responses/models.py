from django.db import models

from utils.models import TimestampMixin, UUIDMixin


class FormSend(UUIDMixin, TimestampMixin):
    form_version = models.ForeignKey(
        "forms.FormVersion",
        on_delete=models.CASCADE,
        related_name="sends",
        db_column="form_version_id",
    )
    sent_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="form_sends",
        db_column="sent_by_id",
    )
    sent_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "form_sends"
        ordering = ["-sent_at"]  # noqa: RUF012

    def __str__(self):
        return f"Send {self.form_version} by {self.sent_by}"


class IntervieweeToken(UUIDMixin, TimestampMixin):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("completed", "Completed"),
        ("expired", "Expired"),
    )

    form_send = models.ForeignKey(
        FormSend,
        on_delete=models.CASCADE,
        related_name="tokens",
        db_column="form_send_id",
    )
    email = models.EmailField(max_length=255)
    token_hash = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "interviewee_tokens"
        ordering = ["-created_at"]  # noqa: RUF012

    def __str__(self):
        return f"Token for {self.email} ({self.status})"


class Response(UUIDMixin, TimestampMixin):
    interview_token = models.ForeignKey(
        IntervieweeToken,
        on_delete=models.CASCADE,
        related_name="responses",
        db_column="interview_token_id",
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    response_data = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "responses"
        ordering = ["-submitted_at"]  # noqa: RUF012

    def __str__(self):
        return f"Response {self.id}"


class Answer(UUIDMixin, TimestampMixin):
    response = models.ForeignKey(
        Response,
        on_delete=models.CASCADE,
        related_name="answers",
        db_column="response_id",
    )
    question = models.ForeignKey(
        "forms.Question",
        on_delete=models.PROTECT,
        related_name="answers",
        db_column="question_id",
    )
    value = models.TextField()

    class Meta:
        db_table = "answers"
        unique_together = ("response", "question")

    def __str__(self):
        return f"Answer to {self.question}"[:50]
