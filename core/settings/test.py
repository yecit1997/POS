"""Settings used by the automated test suite."""

from .dev import *  # noqa: F403

# Use an in-memory database so tests are fast and isolated.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    },
}

# Faster password hashing for tests only.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
    },
}
FORCE_PASSWORD_CHANGE = False

# Keep media writes out of the project directory during tests.
MEDIA_ROOT = "/tmp/pos-test-media"
