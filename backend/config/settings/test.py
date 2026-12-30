from config.settings.base import *

DEBUG = False

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Speed up password hashing in tests
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Run Celery tasks synchronously in tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Never hit real AI providers in tests; keep the mock provider deterministic
AI_MOCK = True

# Runtime model overrides are disabled by default in tests so real-provider
# tests never touch Redis; the resolver/store are exercised directly with an
# injected in-memory store instead.
RUNTIME_CONFIG_ENABLED = False

# Rate limiting is disabled in tests so synthesis never touches Redis; the
# limiter is exercised directly in test_ratelimit.py / test_tts.py.
TTS_RATE_LIMIT_ENABLED = False

# Use local filesystem storage in tests (no RustFS needed)
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "audio": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "handwriting": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
MEDIA_ROOT = "/tmp/quests-test-media"
MEDIA_URL = "/media/"
