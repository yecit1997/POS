"""Backwards-compatible re-export.

The validator now lives in :mod:`core.validators`, but migration ``0002``
references this module path. Keeping the re-export avoids rewriting an
already-applied migration.
"""

from core.validators import MAX_IMAGE_SIZE, validate_image_size

__all__ = ["MAX_IMAGE_SIZE", "validate_image_size"]
