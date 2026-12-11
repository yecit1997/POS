"""Middlewares related to the users application."""

from django.conf import settings
from django.shortcuts import redirect

# Views that a user with a pending password change must still be able to
# access. Note that ``process_view`` runs after URL resolution, so
# ``request.resolver_match`` is available here.
ALLOWED_VIEW_NAMES = {
    "users:login",
    "users:logout",
    "users:password_change",
    "users:password_change_done",
    "users:password_reset",
    "users:password_reset_done",
    "users:password_reset_confirm",
    "users:password_reset_complete",
}


class ForcePasswordChangeMiddleware:
    """Redirect authenticated users that must change their password.

    The check is opt-in through ``settings.FORCE_PASSWORD_CHANGE`` so local
    development does not become unnecessarily annoying.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not getattr(settings, "FORCE_PASSWORD_CHANGE", False):
            return None

        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return None

        if not getattr(user, "debe_cambiar_password", False):
            return None

        match = request.resolver_match
        if match and match.view_name in ALLOWED_VIEW_NAMES:
            return None

        # Avoid breaking static/media assets requested by the browser while
        # the user is being redirected.
        if request.path.startswith(settings.STATIC_URL) or request.path.startswith(
            settings.MEDIA_URL
        ):
            return None
        if request.path == "/favicon.ico":
            return None

        return redirect("users:password_change")
