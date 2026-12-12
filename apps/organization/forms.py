from django import forms

from .models import Sucursal


class SucursalForm(forms.ModelForm):
    class Meta:
        model = Sucursal
        fields = ("codigo", "nombre", "direccion", "telefono", "correo", "encargado", "activa")
        widgets = {
            "direccion": forms.TextInput(attrs={"autocomplete": "street-address"}),
            "telefono": forms.TextInput(attrs={"autocomplete": "tel"}),
        }
