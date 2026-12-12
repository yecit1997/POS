"""Access-control mixins shared by the POS modules."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect

from apps.users.models import Usuario


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Allow access to superusers and an explicit set of business roles."""

    allowed_roles: tuple[str, ...] = ()
    permission_denied_message = "No tienes permisos para acceder a esta sección."

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_superuser or user.rol in self.allowed_roles)

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, self.permission_denied_message)
            return redirect("home")
        return super().handle_no_permission()


class AdministracionRequiredMixin(RoleRequiredMixin):
    allowed_roles = (Usuario.Rol.ADMINISTRADOR, Usuario.Rol.GERENTE)
    permission_denied_message = "Solo administradores y gerentes pueden acceder aquí."


class CatalogoRequiredMixin(RoleRequiredMixin):
    allowed_roles = (
        Usuario.Rol.ADMINISTRADOR,
        Usuario.Rol.GERENTE,
        Usuario.Rol.SUPERVISOR,
        Usuario.Rol.ALMACENISTA,
    )
    permission_denied_message = "No tienes permisos para administrar el catálogo."


class InventarioRequiredMixin(RoleRequiredMixin):
    allowed_roles = (
        Usuario.Rol.ADMINISTRADOR,
        Usuario.Rol.GERENTE,
        Usuario.Rol.SUPERVISOR,
        Usuario.Rol.ALMACENISTA,
    )
    permission_denied_message = "No tienes permisos para administrar el inventario."


class ComprasRequiredMixin(RoleRequiredMixin):
    allowed_roles = (
        Usuario.Rol.ADMINISTRADOR,
        Usuario.Rol.GERENTE,
        Usuario.Rol.SUPERVISOR,
        Usuario.Rol.ALMACENISTA,
    )
    permission_denied_message = "No tienes permisos para administrar las compras."


class VentasRequiredMixin(RoleRequiredMixin):
    allowed_roles = (
        Usuario.Rol.ADMINISTRADOR,
        Usuario.Rol.GERENTE,
        Usuario.Rol.SUPERVISOR,
        Usuario.Rol.CAJERO,
        Usuario.Rol.VENDEDOR,
    )
    permission_denied_message = "No tienes permisos para operar el punto de venta."


class CajaRequiredMixin(RoleRequiredMixin):
    allowed_roles = (
        Usuario.Rol.ADMINISTRADOR,
        Usuario.Rol.GERENTE,
        Usuario.Rol.SUPERVISOR,
        Usuario.Rol.CAJERO,
    )
    permission_denied_message = "No tienes permisos para operar la caja."


class ClientesRequiredMixin(RoleRequiredMixin):
    allowed_roles = (
        Usuario.Rol.ADMINISTRADOR,
        Usuario.Rol.GERENTE,
        Usuario.Rol.SUPERVISOR,
        Usuario.Rol.CAJERO,
        Usuario.Rol.VENDEDOR,
    )
    permission_denied_message = "No tienes permisos para administrar clientes."
