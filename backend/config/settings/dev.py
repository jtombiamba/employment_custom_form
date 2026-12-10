from .base import *  # noqa: F401,F403

DEBUG = True

# Development: use Mailhog (runs on port 1025 in docker-compose.dev.yml)
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "mailhog"
EMAIL_PORT = 1025
EMAIL_HOST_USER = ""
EMAIL_HOST_PASSWORD = ""
EMAIL_USE_TLS = False

# Allow all CORS in dev
CORS_ALLOW_ALL_ORIGINS = True
