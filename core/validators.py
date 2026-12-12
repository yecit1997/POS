"""Validators shared across the project."""

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_image_size(value):
    """Reject images larger than the allowed limit."""
    if value and value.size > MAX_IMAGE_SIZE:
        raise ValidationError(
            _("La imagen no puede superar los 5 MB."),
            code="image_too_large",
        )
