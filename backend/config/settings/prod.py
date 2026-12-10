from .base import *  # noqa: F401,F403

DEBUG = False

# Production: use SMTP email backend
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# Security settings for production
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
