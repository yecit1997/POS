from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    BaseUserCreationForm,
    PasswordResetForm,
    UserChangeForm,
)

from .models import Usuario

FORM_WIDGETS = {
    "fecha_ingreso": forms.DateInput(attrs={"type": "date"}),
    "notas": forms.Textarea(attrs={"rows": 3}),
    "telefono": forms.TextInput(attrs={"autocomplete": "tel"}),
    "direccion": forms.TextInput(attrs={"autocomplete": "street-address"}),
}


class CorreoUnicoMixin:
    """Validate that the email is unique, ignoring case."""

    def clean_correo(self):
        correo = self.cleaned_data.get("correo")
        if not correo:
            return correo

        correo = correo.strip().lower()
        queryset = Usuario.objects.filter(correo__iexact=correo)
        if not self.instance._state.adding:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError("Ya existe un usuario con este correo electrónico.")
        return correo


class UsuarioAuthenticationForm(AuthenticationForm):
    """Login form using email instead of a username."""

    username = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={
                "autofocus": True,
                "autocomplete": "email",
                "placeholder": "nombre@ejemplo.com",
            }
        ),
    )


class UsuarioCreationForm(CorreoUnicoMixin, BaseUserCreationForm):
    """Admin/user-management form for creating users with a password."""

    class Meta:
        model = Usuario
        fields = (
            "correo",
            "nombre",
            "apellido",
            "telefono",
            "direccion",
            "rol",
            "estado",
            "codigo_empleado",
            "documento_identidad",
            "fecha_ingreso",
            "sucursal",
            "foto",
            "debe_cambiar_password",
            "notas",
        )
        widgets = FORM_WIDGETS


class UsuarioUpdateForm(CorreoUnicoMixin, forms.ModelForm):
    """Form for editing an existing user without changing the password."""

    class Meta:
        model = Usuario
        fields = (
            "correo",
            "nombre",
            "apellido",
            "telefono",
            "direccion",
            "rol",
            "estado",
            "codigo_empleado",
            "documento_identidad",
            "fecha_ingreso",
            "sucursal",
            "foto",
            "debe_cambiar_password",
            "notas",
        )
        widgets = FORM_WIDGETS


class UsuarioChangeForm(CorreoUnicoMixin, UserChangeForm):
    """Admin form for editing users."""

    class Meta(UserChangeForm.Meta):
        model = Usuario
        fields = "__all__"
        widgets = FORM_WIDGETS


class UsuarioPasswordResetForm(PasswordResetForm):
    """Password reset form that uses ``estado`` instead of ``is_active``.

    Django's default implementation filters on a database ``is_active`` field.
    In this project ``is_active`` is a derived property, so the query must be
    expressed in terms of the real ``estado`` column.
    """

    def get_users(self, email):
        email = (email or "").strip()
        if not email:
            return iter(())

        active_users = Usuario.objects.activos().filter(correo__iexact=email)
        return (
            usuario
            for usuario in active_users
            if usuario.has_usable_password() and usuario.correo.lower() == email.lower()
        )


class UsuarioBajaForm(forms.Form):
    """Ask for an optional reason before deactivating a user."""

    motivo = forms.CharField(
        label="Motivo de la baja",
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Ej. Fin de contrato, renuncia, cambio de puesto...",
            }
        ),
        help_text="Opcional. Se guarda como historial interno de la baja.",
    )
