"""
Development settings.
"""

from .base import *  # noqa: F403
from .base import env

# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
DEBUG = True
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1", "[::1]"])

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
# The base MAILERS configuration uses the console backend by default in
# development. Override EMAIL_BACKEND in .env to use a real SMTP server.

# ---------------------------------------------------------------------------
# Security (relaxed for local development)
# ---------------------------------------------------------------------------
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
