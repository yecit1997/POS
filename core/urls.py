"""
URL configuration for the POS project.

The `urlpatterns` list routes URLs to views. For more information, see:
https://docs.djangoproject.com/en/6.1/topics/http/urls/
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("usuarios/", include("apps.users.urls")),
    path(
        "",
        RedirectView.as_view(pattern_name="users:perfil", permanent=False),
        name="home",
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
