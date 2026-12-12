from django.urls import path

from . import views

app_name = "cash"

urlpatterns = [
    path("", views.SesionCajaListView.as_view(), name="list"),
    path("abrir/", views.SesionCajaCreateView.as_view(), name="create"),
    path("<int:pk>/", views.SesionCajaDetailView.as_view(), name="detail"),
    path("<int:pk>/cerrar/", views.SesionCajaCloseView.as_view(), name="close"),
    path(
        "<int:pk>/movimientos/nuevo/",
        views.MovimientoCajaCreateView.as_view(),
        name="movimiento_create",
    ),
]
