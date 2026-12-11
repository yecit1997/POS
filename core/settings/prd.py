"""
Production settings.

This module is intentionally strict: missing or unsafe environment variables
must stop the application at startup instead of silently falling back to
development defaults.
"""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import env

# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
DEBUG = False

SECRET_KEY = env("SECRET_KEY")
if SECRET_KEY.startswith("django-insecure-") or len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5:
    raise ImproperlyConfigured(
        "SECRET_KEY must be a strong, random value of at least 50 characters "
        "and must not use the insecure development prefix."
    )

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("ALLOWED_HOSTS must contain at least one host.")

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DATABASES = {
    "default": env.db("DATABASE_URL"),
}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
mailer_backend = env("EMAIL_BACKEND")
if mailer_backend.endswith("console.EmailBackend"):
    raise ImproperlyConfigured(
        "EMAIL_BACKEND must use a real email backend in production, not the console backend."
    )

mailer_options = {}
if mailer_backend == "django.core.mail.backends.smtp.EmailBackend":
    use_ssl = env.bool("EMAIL_USE_SSL", default=False)
    use_tls = env.bool("EMAIL_USE_TLS", default=not use_ssl)
    if use_ssl and use_tls:
        raise ImproperlyConfigured("EMAIL_USE_SSL and EMAIL_USE_TLS are mutually exclusive.")
    mailer_options = {
        "host": env("EMAIL_HOST", default="localhost"),
        "port": env.int("EMAIL_PORT", default=465 if use_ssl else 587),
        "username": env("EMAIL_HOST_USER", default=""),
        "password": env("EMAIL_HOST_PASSWORD", default=""),
        "use_ssl": use_ssl,
        "use_tls": use_tls,
        "timeout": env.int("EMAIL_TIMEOUT", default=10),
    }

MAILERS = {
    "default": {
        "BACKEND": mailer_backend,
        "OPTIONS": mailer_options,
    },
}

# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
FORCE_PASSWORD_CHANGE = env.bool("FORCE_PASSWORD_CHANGE", default=True)

# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------
# Only trust X-Forwarded-Proto when the application is actually behind a
# trusted reverse proxy. Otherwise a client could forge the header.
SECURE_PROXY_SSL_HEADER = None
if env.bool("USE_X_FORWARDED_PROTO", default=False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=60 * 60 * 24 * 30)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = env.bool("SECURE_HSTS_PRELOAD", default=False)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# ---------------------------------------------------------------------------
# CSRF
# ---------------------------------------------------------------------------
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
