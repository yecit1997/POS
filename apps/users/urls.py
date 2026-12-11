from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    # Authentication
    path("login/", views.UsuarioLoginView.as_view(), name="login"),
    path("logout/", views.UsuarioLogoutView.as_view(), name="logout"),
    path(
        "password/cambiar/",
        views.UsuarioPasswordChangeView.as_view(),
        name="password_change",
    ),
    path(
        "password/cambiada/",
        views.UsuarioPasswordChangeDoneView.as_view(),
        name="password_change_done",
    ),
    path(
        "password/recuperar/",
        views.UsuarioPasswordResetView.as_view(),
        name="password_reset",
    ),
    path(
        "password/recuperar/enviado/",
        views.UsuarioPasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "password/recuperar/<uidb64>/<token>/",
        views.UsuarioPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "password/recuperar/completado/",
        views.UsuarioPasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    # Current user
    path("perfil/", views.PerfilView.as_view(), name="perfil"),
    # User management
    path("", views.UsuarioListView.as_view(), name="list"),
    path("nuevo/", views.UsuarioCreateView.as_view(), name="create"),
    path("<uuid:pk>/", views.UsuarioDetailView.as_view(), name="detail"),
    path("<uuid:pk>/editar/", views.UsuarioUpdateView.as_view(), name="update"),
    path("<uuid:pk>/baja/", views.UsuarioBajaView.as_view(), name="baja"),
]
