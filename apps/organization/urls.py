from django.urls import path

from . import views

app_name = "organization"

urlpatterns = [
    path("", views.SucursalListView.as_view(), name="list"),
    path("nueva/", views.SucursalCreateView.as_view(), name="create"),
    path("<int:pk>/editar/", views.SucursalUpdateView.as_view(), name="update"),
]
