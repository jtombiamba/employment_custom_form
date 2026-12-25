"""Runtime AI model overrides.

Each row pins a concrete model for a ``(capability, provider)`` pair (e.g.
``text:qwen`` -> ``qwen-flash``). The row is the Postgres source of truth and is
mirrored to Redis so workers can resolve the active model on the fly without a
redeploy or a database hit per AI call.
"""

from django.db import models

from utils.models import TimestampMixin

# The (capability, provider) pairs that accept a runtime model override.
MODEL_KEYS = (
    "text:qwen",
    "text:gemini",
    "vision:qwen",
    "vision:gemini",
    "tts:qwen",
    "tts:gemini",
    "tts:openrouter",
    "embedding:qwen",
)

KEY_CHOICES = tuple((key, key) for key in MODEL_KEYS)


class RuntimeModelSetting(TimestampMixin):
    """A per-capability/provider model override, mirroring to Redis on save."""

    key = models.CharField(max_length=50, choices=KEY_CHOICES, unique=True)
    value = models.CharField(max_length=255)
    enabled = models.BooleanField(default=True)

    class Meta:
        db_table = "runtime_model_settings"
        ordering = ["key"]  # noqa: RUF012

    def __str__(self):
        return f"{self.key} -> {self.value}"
