from django import forms

from .models import Cliente


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = (
            "nombre",
            "apellido",
            "documento_identidad",
            "telefono",
            "correo",
            "direccion",
            "fecha_nacimiento",
            "notas",
            "activo",
        )
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}),
            "notas": forms.Textarea(attrs={"rows": 3}),
            "telefono": forms.TextInput(attrs={"autocomplete": "tel"}),
            "correo": forms.EmailInput(attrs={"autocomplete": "email"}),
            "direccion": forms.TextInput(attrs={"autocomplete": "street-address"}),
        }
