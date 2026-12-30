import json
import os
from datetime import timedelta
from pathlib import Path

from django_guid.integrations import CeleryIntegration
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def _json_env(name, default):
    """Parse an env var as JSON, falling back to ``default`` on missing/invalid."""
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


SECRET_KEY = os.getenv("SECRET_KEY", "django-insecure-dev-only")

DEBUG = os.getenv("DEBUG", "True") == "True"

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_guid",
    # Local apps
    "apps.accounts.apps.AccountsConfig",
    "apps.forms.apps.FormsConfig",
    "apps.responses.apps.ResponsesConfig",
    "apps.quests.apps.QuestsConfig",
    "apps.jobs.apps.JobsConfig",
    "apps.curriculum.apps.CurriculumConfig",
    "apps.aisettings.apps.AisettingsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django_guid.middleware.guid_middleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME", "custom_form"),
        "USER": os.getenv("DB_USER", "form_user"),
        "PASSWORD": os.getenv("DB_PASSWORD", "devpassword"),
        "HOST": os.getenv("DB_HOST", "db"),
        "PORT": os.getenv("DB_PORT", "5432"),
    }
}

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Media files (RustFS via django-storages)
RUSTFS_ENDPOINT = os.getenv("RUSTFS_ENDPOINT", "http://rustfs:9000")
RUSTFS_PUBLIC_ENDPOINT = os.getenv("RUSTFS_PUBLIC_ENDPOINT", "")
RUSTFS_ACCESS_KEY = os.getenv("RUSTFS_ACCESS_KEY", "minioadmin")
RUSTFS_SECRET_KEY = os.getenv("RUSTFS_SECRET_KEY", "minioadmin")
RUSTFS_BUCKET = os.getenv("RUSTFS_BUCKET", "form-pdfs")
RUSTFS_USE_SSL = os.getenv("RUSTFS_USE_SSL", "False") == "True"

STORAGES = {
    "default": {
        "BACKEND": "config.storage.RustFSStorage",
        "OPTIONS": {
            "endpoint_url": RUSTFS_ENDPOINT,
            "access_key": RUSTFS_ACCESS_KEY,
            "secret_key": RUSTFS_SECRET_KEY,
            "bucket_name": RUSTFS_BUCKET,
            "use_ssl": RUSTFS_USE_SSL,
            "location": "pdfs",
        },
    },
    "audio": {
        "BACKEND": "config.storage.RustFSStorage",
        "OPTIONS": {
            "endpoint_url": RUSTFS_ENDPOINT,
            "access_key": RUSTFS_ACCESS_KEY,
            "secret_key": RUSTFS_SECRET_KEY,
            "bucket_name": RUSTFS_BUCKET,
            "use_ssl": RUSTFS_USE_SSL,
        },
    },
    "handwriting": {
        "BACKEND": "config.storage.RustFSStorage",
        "OPTIONS": {
            "endpoint_url": RUSTFS_ENDPOINT,
            "access_key": RUSTFS_ACCESS_KEY,
            "secret_key": RUSTFS_SECRET_KEY,
            "bucket_name": RUSTFS_BUCKET,
            "use_ssl": RUSTFS_USE_SSL,
        },
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# Media files
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_CDN_URL = os.getenv("MEDIA_CDN_URL", "")

# Handwriting images are processed in memory and discarded by default (GDPR).
# Enable this flag only when storing the child's photo for the report is
# legally cleared; the write is best-effort and never blocks the answer.
STORE_HANDWRITING_IMAGES = os.getenv("STORE_HANDWRITING_IMAGES", "False") == "True"

# Custom user model
AUTH_USER_MODEL = "accounts.User"

# REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
    "DEFAULT_PARSER_CLASSES": (
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
        "rest_framework.parsers.FormParser",
    ),
    "EXCEPTION_HANDLER": "config.exception_handler.custom_exception_handler",
}

# JWT Settings
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=int(os.getenv("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", "30"))
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        minutes=int(os.getenv("JWT_REFRESH_TOKEN_LIFETIME_MINUTES", "1440"))
    ),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# Auth cookie (refresh token persistence across page refreshes)
AUTH_COOKIE_NAME = os.getenv("AUTH_COOKIE_NAME", "refresh_token")
AUTH_COOKIE_MAX_AGE = 24 * 60 * 60  # 24h
AUTH_COOKIE_SECURE = os.getenv("AUTH_COOKIE_SECURE", "False") == "True"
AUTH_COOKIE_SAMESITE = "Lax"
AUTH_COOKIE_PATH = "/"

# Correlation ID (django-guid)
DJANGO_GUID = {
    "GUID_HEADER_NAME": "X-Request-ID",
    "VALIDATE_GUID": False,
    "RETURN_HEADER": True,
    "EXPOSE_HEADER": True,
    "INTEGRATIONS": [
        CeleryIntegration(use_django_logging=True, log_parent=True),
    ],
    "IGNORE_URLS": [],
    "UUID_LENGTH": 32,
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "correlation_id": {"()": "django_guid.log_filters.CorrelationId"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["correlation_id"],
            "formatter": "verbose",
        },
    },
    "formatters": {
        "verbose": {
            "format": "%(levelname)s %(asctime)s %(module)s [%(correlation_id)s] %(message)s",
        },
    },
    "loggers": {
        "": {"handlers": ["console"], "level": "INFO"},
        "apps.quests": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# CORS
CORS_ALLOWED_ORIGINS = os.getenv(
    "CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173"
).split(",")
CORS_ALLOW_CREDENTIALS = True

CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^https://([a-z0-9\-\_]+[.])*ngrok-free\.dev$",
]

# Frontend
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

# Email
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.mailtrap.io")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True") == "True"
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "noreply@customform.com")
# Where "Contact Us" footer messages are delivered to.
CONTACT_EMAIL = os.getenv("CONTACT_EMAIL", DEFAULT_FROM_EMAIL)

# AI providers (Qwen / DashScope and Google Gemini)
AI_PROVIDER = os.getenv("AI_PROVIDER", "mock")
AI_MOCK = os.getenv("AI_MOCK", "True") == "True"
AI_TEXT_PROVIDER = os.getenv("AI_TEXT_PROVIDER", "")
AI_VISION_PROVIDER = os.getenv("AI_VISION_PROVIDER", "")
AI_TTS_PROVIDER = os.getenv("AI_TTS_PROVIDER", "")
AI_EMBEDDING_PROVIDER = os.getenv("AI_EMBEDDING_PROVIDER", "")

# Retrieval-augmented generation (RAG): inject official curriculum passages
# into quest generation. Best-effort — falls back to plain generation on any
# error or empty corpus.
AI_RAG_ENABLED = os.getenv("AI_RAG_ENABLED", "True") == "True"
AI_RAG_TOP_K = int(os.getenv("AI_RAG_TOP_K", "4"))

# Hard cap on the number of challenges a single quest version may hold. Enforced
# both when generating a batch via AI and when adding challenges manually.
QUESTS_MAX_CHALLENGES = int(os.getenv("QUESTS_MAX_CHALLENGES", "20"))

# Circuit breaker (per-capability, in-memory)
AI_CIRCUIT_BREAKER_ENABLED = os.getenv("AI_CIRCUIT_BREAKER_ENABLED", "True") == "True"
AI_CIRCUIT_BREAKER_FAILURE_THRESHOLD = int(
    os.getenv("AI_CIRCUIT_BREAKER_FAILURE_THRESHOLD", "5")
)
AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS = int(
    os.getenv("AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS", "60")
)
# TTS synthesis is fired in bursts (narration + hint per challenge) and is
# cheaper/safer to retry, so its breaker is loosened relative to the others.
AI_CIRCUIT_BREAKER_FAILURE_THRESHOLD_TTS = int(
    os.getenv("AI_CIRCUIT_BREAKER_FAILURE_THRESHOLD_TTS", "10")
)
AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS_TTS = int(
    os.getenv("AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS_TTS", "30")
)
# Behavior when the breaker is open: "fail" (report error / retry) or "skip".
AI_CIRCUIT_OPEN_ACTION_TEXT = os.getenv("AI_CIRCUIT_OPEN_ACTION_TEXT", "fail")
AI_CIRCUIT_OPEN_ACTION_VISION = os.getenv("AI_CIRCUIT_OPEN_ACTION_VISION", "fail")
AI_CIRCUIT_OPEN_ACTION_TTS = os.getenv("AI_CIRCUIT_OPEN_ACTION_TTS", "fail")

# TTS rate limiting (backpressure) — throttle synthesis bursts before they hit
# the provider. Qwen allows ~180 req/min; Gemini TTS is capped at ~100 req/day.
# When a bucket is empty and the wait is short the call sleeps; beyond
# TTS_RATE_LIMIT_MAX_SLEEP_SECONDS it raises TTSRateLimited so the durable job
# is rescheduled instead of blocking a worker.
TTS_RATE_LIMIT_ENABLED = os.getenv("TTS_RATE_LIMIT_ENABLED", "True") == "True"
TTS_RATE_LIMIT_BACKEND = os.getenv("TTS_RATE_LIMIT_BACKEND", "redis")  # redis | memory
TTS_RATE_LIMIT_REDIS_URL = os.getenv("TTS_RATE_LIMIT_REDIS_URL", "redis://redis:6379/2")
TTS_RATE_LIMIT_REDIS_PREFIX = os.getenv("TTS_RATE_LIMIT_REDIS_PREFIX", "tts:rl")
TTS_RATE_LIMIT_MAX_SLEEP_SECONDS = float(
    os.getenv("TTS_RATE_LIMIT_MAX_SLEEP_SECONDS", "5")
)
TTS_QWEN_RATE_LIMIT = int(os.getenv("TTS_QWEN_RATE_LIMIT", "180"))
TTS_QWEN_RATE_LIMIT_WINDOW_SECONDS = int(
    os.getenv("TTS_QWEN_RATE_LIMIT_WINDOW_SECONDS", "60")
)
TTS_GEMINI_DAILY_LIMIT = int(os.getenv("TTS_GEMINI_DAILY_LIMIT", "100"))
TTS_GEMINI_DAILY_WINDOW_SECONDS = int(
    os.getenv("TTS_GEMINI_DAILY_WINDOW_SECONDS", "86400")
)
TTS_OPENROUTER_RATE_LIMIT = int(os.getenv("TTS_OPENROUTER_RATE_LIMIT", "180"))
TTS_OPENROUTER_RATE_LIMIT_WINDOW_SECONDS = int(
    os.getenv("TTS_OPENROUTER_RATE_LIMIT_WINDOW_SECONDS", "60")
)

QWEN_API_KEY = os.getenv("QWEN_API_KEY", "")
QWEN_BASE_URL = os.getenv(
    "QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
)
QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen-plus")
QWEN_EMBEDDING_MODEL = os.getenv("QWEN_EMBEDDING_MODEL", "qwen3.7-text-embedding")
# Embeddings are served on the Model Studio workspace endpoint (Singapore), not
# the same gateway as text/vision. Override with your own workspace host.
QWEN_EMBEDDING_BASE_URL = os.getenv("QWEN_EMBEDDING_BASE_URL", "")
QWEN_VL_MODEL = os.getenv("QWEN_VL_MODEL", "qwen-vl-max")
QWEN_TTS_BASE_URL = os.getenv(
    "QWEN_TTS_BASE_URL", "https://dashscope-intl.aliyuncs.com/api/v1"
)
QWEN_TTS_MODEL = os.getenv("QWEN_TTS_MODEL", "qwen3-tts-flash")
QWEN_TTS_VOICE = os.getenv("QWEN_TTS_VOICE", "Cherry")
QWEN_TTS_LANGUAGE = os.getenv("QWEN_TTS_LANGUAGE", "French")
QWEN_TTS_RATE = float(os.getenv("QWEN_TTS_RATE", "1.0"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_BASE_URL = os.getenv(
    "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"
)
GEMINI_OPENAI_BASE_URL = os.getenv(
    "GEMINI_OPENAI_BASE_URL",
    "https://generativelanguage.googleapis.com/v1beta/openai/",
)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
GEMINI_VL_MODEL = os.getenv("GEMINI_VL_MODEL", "gemini-2.5-flash-lite")
# Gemini TTS goes through the native REST API (``x-goog-api-key``), not the
# OpenAI compatibility layer. ``gemini-3.8-flash-lite-tts`` returns complete
# WAV audio and supports the Extended Voice Library (e.g. ``fr-fr-*`` voices)
# plus ``speech_metadata.style`` for pacing/tone control. Rate is not a
# numeric parameter; it is steered via ``GEMINI_TTS_STYLE``.
GEMINI_TTS_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts")
GEMINI_TTS_VOICE = os.getenv("GEMINI_TTS_VOICE", "fr-fr-tutor-2")
GEMINI_TTS_STYLE = os.getenv("GEMINI_TTS_STYLE", "")
GEMINI_TTS_LANGUAGE = os.getenv("GEMINI_TTS_LANGUAGE", "French")
GEMINI_TTS_RATE = float(os.getenv("GEMINI_TTS_RATE", "0.85"))

# OpenRouter proxies Gemini TTS (and others) behind an OpenAI-style endpoint,
# riding OpenRouter's aggregate provider quota instead of a single Google AI
# Studio project tier. ``OPENROUTER_TTS_FORMAT`` is ``wav`` (a RIFF container)
# by default; ``pcm`` requests raw headerless samples which the provider wraps.
# The Gemini TTS voice is a fixed enum of preset voices (Kore, Puck, Zephyr, ...)
# — the ``fr-fr-*`` Extended Voice Library is only available on the native
# Gemini endpoint, so the default here must come from OpenRouter's enum.
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_TTS_MODEL = os.getenv(
    "OPENROUTER_TTS_MODEL", "google/gemini-3.8-flash-lite-tts"
)
OPENROUTER_TTS_VOICE = os.getenv("OPENROUTER_TTS_VOICE", "Kore")
OPENROUTER_TTS_FORMAT = os.getenv("OPENROUTER_TTS_FORMAT", "wav")
# Delivery instructions sent as ``speech_metadata.style`` upstream (Gemini TTS
# reads ``input`` verbatim, so tone/pacing is steered here rather than in text).
OPENROUTER_TTS_INSTRUCTIONS = os.getenv("OPENROUTER_TTS_INSTRUCTIONS", "")
# Provider-specific passthrough, keyed by provider slug (e.g. "google-ai-studio")
# and merged into ``provider.options``. Other ``speech_metadata`` fields and any
# remaining generation config are forwarded verbatim to Gemini. JSON-encoded.
OPENROUTER_TTS_PROVIDER_OPTIONS = _json_env("OPENROUTER_TTS_PROVIDER_OPTIONS", {})

# Runtime AI model overrides: stored in Postgres and mirrored to Redis so the
# active model can be switched on the fly from the admin without a redeploy.
# Redis is best-effort — on any failure the resolver falls back to the env-var
# default. Redis database 3 is used (0-2 are broker/results/TTS rate-limit).
RUNTIME_CONFIG_ENABLED = os.getenv("RUNTIME_CONFIG_ENABLED", "True") == "True"
RUNTIME_CONFIG_REDIS_URL = os.getenv("RUNTIME_CONFIG_REDIS_URL", "redis://redis:6379/3")
RUNTIME_CONFIG_REDIS_PREFIX = os.getenv("RUNTIME_CONFIG_REDIS_PREFIX", "ai:model")
RUNTIME_CONFIG_CACHE_TTL = float(os.getenv("RUNTIME_CONFIG_CACHE_TTL", "15"))

# Prometheus metrics
# Expose the ``/metrics`` endpoint on the web process and a dedicated
# ``/metrics`` HTTP server on the Celery worker (process/child memory only).
METRICS_ENABLED = os.getenv("METRICS_ENABLED", "True") == "True"
CELERY_METRICS_PORT = int(os.getenv("CELERY_METRICS_PORT", "9099"))

# Celery
CELERY_BROKER_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/1")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

# Reliability: only acknowledge a task once it has actually completed, so a
# crashed/failed task is redelivered instead of being silently dropped.
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_ACKS_ON_FAILURE_OR_TIMEOUT = False
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1

CELERY_TASK_SOFT_TIME_LIMIT = int(os.getenv("CELERY_TASK_SOFT_TIME_LIMIT", "540"))
CELERY_TASK_TIME_LIMIT = int(os.getenv("CELERY_TASK_TIME_LIMIT", "600"))
CELERY_RESULT_EXPIRES = int(os.getenv("CELERY_RESULT_EXPIRES", "3600"))

# Redis broker: redeliver unacked messages after this many seconds if the
# worker that claimed them dies.
CELERY_BROKER_TRANSPORT_OPTIONS = {
    "visibility_timeout": int(os.getenv("CELERY_VISIBILITY_TIMEOUT", "300")),
}
