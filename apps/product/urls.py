from django.urls import path

from . import views

app_name = "product"

urlpatterns = [
    path("", views.ProductoListView.as_view(), name="list"),
    path("nuevo/", views.ProductoCreateView.as_view(), name="create"),
    path("<int:pk>/", views.ProductoDetailView.as_view(), name="detail"),
    path("<int:pk>/editar/", views.ProductoUpdateView.as_view(), name="update"),
    path("categorias/", views.CategoriaListView.as_view(), name="categorias"),
    path("categorias/nueva/", views.CategoriaCreateView.as_view(), name="categoria_create"),
    path(
        "categorias/<int:pk>/editar/",
        views.CategoriaUpdateView.as_view(),
        name="categoria_update",
    ),
    path("unidades/", views.UnidadMedidaListView.as_view(), name="unidades"),
    path("unidades/nueva/", views.UnidadMedidaCreateView.as_view(), name="unidad_create"),
    path(
        "unidades/<int:pk>/editar/",
        views.UnidadMedidaUpdateView.as_view(),
        name="unidad_update",
    ),
    path("impuestos/", views.ImpuestoListView.as_view(), name="impuestos"),
    path("impuestos/nuevo/", views.ImpuestoCreateView.as_view(), name="impuesto_create"),
    path(
        "impuestos/<int:pk>/editar/",
        views.ImpuestoUpdateView.as_view(),
        name="impuesto_update",
    ),
]
