from django import forms

from apps.organization.models import Sucursal
from apps.product.models import Producto

from .models import MovimientoInventario


class MovimientoInventarioForm(forms.ModelForm):
    TIPOS_MANUALES = (
        MovimientoInventario.Tipo.ENTRADA,
        MovimientoInventario.Tipo.SALIDA,
        MovimientoInventario.Tipo.AJUSTE,
        MovimientoInventario.Tipo.MERMA,
    )

    producto = forms.ModelChoiceField(
        queryset=Producto.objects.filter(activo=True).select_related("unidad_medida"),
        label="Producto",
    )
    sucursal = forms.ModelChoiceField(
        queryset=Sucursal.objects.filter(activa=True),
        label="Sucursal",
    )
    tipo = forms.ChoiceField(
        choices=[(t.value, t.label) for t in TIPOS_MANUALES],
        label="Tipo de movimiento",
    )
    cantidad = forms.DecimalField(
        max_digits=12,
        decimal_places=3,
        label="Cantidad",
        help_text="En ajustes puedes usar valores negativos para disminuir existencias.",
        widget=forms.NumberInput(attrs={"step": "0.001"}),
    )

    class Meta:
        model = MovimientoInventario
        fields = ("producto", "sucursal", "tipo", "cantidad", "referencia", "motivo")
        widgets = {"motivo": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and user.sucursal_id and not self.initial.get("sucursal"):
            self.initial["sucursal"] = user.sucursal

    def clean_cantidad(self):
        cantidad = self.cleaned_data["cantidad"]
        if cantidad == 0:
            raise forms.ValidationError("La cantidad debe ser distinta de cero.")
        return cantidad

    def clean(self):
        cleaned_data = super().clean()
        tipo = cleaned_data.get("tipo")
        cantidad = cleaned_data.get("cantidad")

        if not tipo or cantidad is None:
            return cleaned_data

        if tipo == MovimientoInventario.Tipo.AJUSTE:
            cleaned_data["cantidad"] = cantidad
        elif tipo in {
            MovimientoInventario.Tipo.SALIDA,
            MovimientoInventario.Tipo.MERMA,
        }:
            cleaned_data["cantidad"] = -abs(cantidad)
        else:
            cleaned_data["cantidad"] = abs(cantidad)

        return cleaned_data
