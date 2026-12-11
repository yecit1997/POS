from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeDoneView,
    PasswordChangeView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import (
    UsuarioAuthenticationForm,
    UsuarioBajaForm,
    UsuarioCreationForm,
    UsuarioPasswordResetForm,
    UsuarioUpdateForm,
)
from .models import Usuario


class UsuarioAdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Restrict user management to users allowed to administer accounts."""

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.puede_gestionar_usuarios

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(
                self.request,
                "No tienes permisos para administrar usuarios.",
            )
            return redirect("users:perfil")
        return super().handle_no_permission()


class UsuarioSuccessMessageMixin(SuccessMessageMixin):
    """Build success messages from the saved object instead of form data."""

    def get_success_message(self, cleaned_data):
        usuario = getattr(self, "object", None)
        return self.success_message % {
            "nombre_completo": getattr(usuario, "nombre_completo", "Usuario"),
        }


class UsuarioFormContextMixin:
    """Shared context for create and update forms."""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["submit_label"] = (
            "Guardar cambios" if getattr(self, "object", None) else "Crear usuario"
        )
        return context


class UsuarioListView(UsuarioAdminRequiredMixin, ListView):
    model = Usuario
    template_name = "users/usuario_list.html"
    context_object_name = "usuarios"
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        rol = self.request.GET.get("rol", "").strip()
        estado = self.request.GET.get("estado", "").strip()

        if q:
            queryset = queryset.filter(
                Q(nombre__icontains=q)
                | Q(apellido__icontains=q)
                | Q(correo__icontains=q)
                | Q(codigo_empleado__icontains=q)
                | Q(telefono__icontains=q)
            )

        if rol in Usuario.Rol.values:
            queryset = queryset.filter(rol=rol)

        if estado in Usuario.Estado.values:
            queryset = queryset.filter(estado=estado)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["roles"] = Usuario.Rol.choices
        context["estados"] = Usuario.Estado.choices
        context["filtros"] = {
            "q": self.request.GET.get("q", ""),
            "rol": self.request.GET.get("rol", ""),
            "estado": self.request.GET.get("estado", ""),
        }
        return context


class UsuarioDetailView(UsuarioAdminRequiredMixin, DetailView):
    model = Usuario
    template_name = "users/usuario_detail.html"
    context_object_name = "usuario"


class UsuarioCreateView(
    UsuarioAdminRequiredMixin,
    UsuarioSuccessMessageMixin,
    UsuarioFormContextMixin,
    CreateView,
):
    model = Usuario
    form_class = UsuarioCreationForm
    template_name = "users/usuario_form.html"
    success_url = reverse_lazy("users:list")
    success_message = "El usuario %(nombre_completo)s se creó correctamente."


class UsuarioUpdateView(
    UsuarioAdminRequiredMixin,
    UsuarioSuccessMessageMixin,
    UsuarioFormContextMixin,
    UpdateView,
):
    model = Usuario
    form_class = UsuarioUpdateForm
    template_name = "users/usuario_form.html"
    success_url = reverse_lazy("users:list")
    success_message = "El usuario %(nombre_completo)s se actualizó correctamente."

    def form_valid(self, form):
        # Avoid an administrator locking themselves out of the application.
        if (
            self.object.pk == self.request.user.pk
            and form.cleaned_data.get("estado") != Usuario.Estado.ACTIVO
        ):
            messages.error(
                self.request,
                "No puedes desactivar tu propia cuenta desde este formulario.",
            )
            return self.form_invalid(form)
        return super().form_valid(form)


class UsuarioBajaView(UsuarioAdminRequiredMixin, DetailView):
    """Deactivate a user instead of physically deleting the record.

    Users are referenced by sales, cash movements and audit logs in a POS, so
    a logical "baja" keeps historical data intact.
    """

    model = Usuario
    template_name = "users/usuario_baja.html"
    context_object_name = "usuario"

    def get_queryset(self):
        return super().get_queryset().exclude(pk=self.request.user.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("form", UsuarioBajaForm())
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = UsuarioBajaForm(request.POST)

        if not form.is_valid():
            return self.render_to_response(
                self.get_context_data(form=form),
            )

        usuario = self.object
        usuario.estado = Usuario.Estado.INACTIVO
        usuario.motivo_baja = form.cleaned_data["motivo"]
        usuario.save()

        messages.success(
            request,
            f"El usuario {usuario.nombre_completo} se dio de baja correctamente.",
        )
        return redirect("users:detail", pk=usuario.pk)


class PerfilView(LoginRequiredMixin, DetailView):
    model = Usuario
    template_name = "users/usuario_detail.html"
    context_object_name = "usuario"

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["es_perfil"] = True
        return context


class UsuarioLoginView(LoginView):
    template_name = "users/login.html"
    authentication_form = UsuarioAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.debe_cambiar_password:
            return reverse("users:password_change")

        redirect_to = self.get_redirect_url()
        if redirect_to:
            return redirect_to
        if self.request.user.puede_gestionar_usuarios:
            return reverse("users:list")
        return reverse("users:perfil")


class UsuarioLogoutView(LogoutView):
    next_page = reverse_lazy("users:login")


class UsuarioPasswordChangeView(
    LoginRequiredMixin,
    UsuarioSuccessMessageMixin,
    PasswordChangeView,
):
    template_name = "users/password_change_form.html"
    success_url = reverse_lazy("users:password_change_done")
    success_message = "Tu contraseña se actualizó correctamente."

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.request.user
        if user.debe_cambiar_password:
            user.debe_cambiar_password = False
            user.save(update_fields=["debe_cambiar_password"])
        return response


class UsuarioPasswordChangeDoneView(LoginRequiredMixin, PasswordChangeDoneView):
    template_name = "users/password_change_done.html"


class UsuarioPasswordResetView(PasswordResetView):
    template_name = "users/password_reset_form.html"
    email_template_name = "users/password_reset_email.txt"
    subject_template_name = "users/password_reset_subject.txt"
    form_class = UsuarioPasswordResetForm
    success_url = reverse_lazy("users:password_reset_done")


class UsuarioPasswordResetDoneView(PasswordResetDoneView):
    template_name = "users/password_reset_done.html"


class UsuarioPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "users/password_reset_confirm.html"
    success_url = reverse_lazy("users:password_reset_complete")

    def form_valid(self, form):
        response = super().form_valid(form)
        user = form.user
        if user.debe_cambiar_password:
            user.debe_cambiar_password = False
            user.save(update_fields=["debe_cambiar_password"])
        return response


class UsuarioPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "users/password_reset_complete.html"
