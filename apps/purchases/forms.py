from decimal import Decimal

from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from apps.organization.models import Sucursal
from apps.product.models import Producto

from .models import Compra, DetalleCompra, Proveedor


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = (
            "nombre",
            "rfc",
            "contacto",
            "telefono",
            "correo",
            "direccion",
            "notas",
            "activo",
        )
        widgets = {
            "notas": forms.Textarea(attrs={"rows": 3}),
            "direccion": forms.TextInput(attrs={"autocomplete": "street-address"}),
            "telefono": forms.TextInput(attrs={"autocomplete": "tel"}),
            "correo": forms.EmailInput(attrs={"autocomplete": "email"}),
        }


class CompraForm(forms.ModelForm):
    class Meta:
        model = Compra
        fields = ("proveedor", "sucursal", "notas")
        widgets = {"notas": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["proveedor"].queryset = Proveedor.objects.filter(activo=True)
        self.fields["sucursal"].queryset = Sucursal.objects.filter(activa=True)

        if user and user.sucursal_id and not self.initial.get("sucursal"):
            self.initial["sucursal"] = user.sucursal


class DetalleCompraForm(forms.ModelForm):
    producto = forms.ModelChoiceField(
        queryset=Producto.objects.filter(activo=True),
        label="Producto",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    cantidad = forms.DecimalField(
        max_digits=12,
        decimal_places=3,
        min_value=Decimal("0.001"),
        label="Cantidad",
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.001", "min": "0.001"}),
    )
    costo_unitario = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0"),
        label="Costo unitario",
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
    )

    class Meta:
        model = DetalleCompra
        fields = ("producto", "cantidad", "costo_unitario")


class BaseDetalleCompraFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        detalles = [
            form
            for form in self.forms
            if form.cleaned_data
            and not form.cleaned_data.get("DELETE")
            and form.cleaned_data.get("producto")
        ]
        if not detalles:
            raise forms.ValidationError("Agrega al menos un producto a la compra.")


DetalleCompraFormSet = inlineformset_factory(
    Compra,
    DetalleCompra,
    form=DetalleCompraForm,
    formset=BaseDetalleCompraFormSet,
    extra=5,
    can_delete=True,
)
