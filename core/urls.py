"""
URL configuration for the POS project.

The `urlpatterns` list routes URLs to views. For more information, see:
https://docs.djangoproject.com/en/6.1/topics/http/urls/
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .views import DashboardView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", DashboardView.as_view(), name="home"),
    path("usuarios/", include("apps.users.urls")),
    path("sucursales/", include("apps.organization.urls")),
    path("catalogo/", include("apps.product.urls")),
    path("inventario/", include("apps.inventory.urls")),
    path("clientes/", include("apps.customers.urls")),
    path("ventas/", include("apps.sales.urls")),
    path("compras/", include("apps.purchases.urls")),
    path("caja/", include("apps.cash.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
