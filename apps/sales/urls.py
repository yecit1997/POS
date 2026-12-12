from django.urls import path

from . import views

app_name = "sales"

urlpatterns = [
    path("", views.VentaListView.as_view(), name="list"),
    path("nueva/", views.VentaCreateView.as_view(), name="create"),
    path("<int:pk>/", views.VentaDetailView.as_view(), name="detail"),
    path("<int:pk>/editar/", views.VentaUpdateView.as_view(), name="update"),
    path("<int:pk>/pagos/nuevo/", views.PagoCreateView.as_view(), name="pago_create"),
    path("<int:pk>/confirmar/", views.VentaConfirmView.as_view(), name="confirm"),
    path("<int:pk>/cancelar/", views.VentaCancelView.as_view(), name="cancel"),
]
