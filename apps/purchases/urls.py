from django.urls import path

from . import views

app_name = "purchases"

urlpatterns = [
    path("", views.CompraListView.as_view(), name="list"),
    path("nueva/", views.CompraCreateView.as_view(), name="create"),
    path("<int:pk>/", views.CompraDetailView.as_view(), name="detail"),
    path("<int:pk>/editar/", views.CompraUpdateView.as_view(), name="update"),
    path("<int:pk>/recibir/", views.CompraReceiveView.as_view(), name="receive"),
    path("<int:pk>/cancelar/", views.CompraCancelView.as_view(), name="cancel"),
    path("proveedores/", views.ProveedorListView.as_view(), name="proveedores"),
    path(
        "proveedores/nuevo/",
        views.ProveedorCreateView.as_view(),
        name="proveedor_create",
    ),
    path(
        "proveedores/<int:pk>/editar/",
        views.ProveedorUpdateView.as_view(),
        name="proveedor_update",
    ),
]
