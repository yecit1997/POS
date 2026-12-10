from django import forms
from django.contrib.auth.forms import BaseUserCreationForm, UserChangeForm

from .models import Usuario


class UsuarioCreationForm(BaseUserCreationForm):
    """Admin form for creating users with email-based authentication."""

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

    def clean_correo(self):
        correo = self.cleaned_data["correo"].strip().lower()
        if Usuario.objects.filter(correo__iexact=correo).exists():
            raise forms.ValidationError("Ya existe un usuario con este correo electrónico.")
        return correo


class UsuarioChangeForm(UserChangeForm):
    """Admin form for editing users."""

    class Meta(UserChangeForm.Meta):
        model = Usuario
        fields = "__all__"

    def clean_correo(self):
        correo = self.cleaned_data["correo"].strip().lower()
        queryset = Usuario.objects.filter(correo__iexact=correo)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError("Ya existe un usuario con este correo electrónico.")
        return correo
