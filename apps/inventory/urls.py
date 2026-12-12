from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("", views.ExistenciaListView.as_view(), name="existencias"),
    path("movimientos/", views.MovimientoListView.as_view(), name="movimientos"),
    path("movimientos/nuevo/", views.MovimientoCreateView.as_view(), name="movimiento_create"),
]
