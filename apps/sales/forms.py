from decimal import Decimal

from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from apps.customers.models import Cliente
from apps.organization.models import Sucursal
from apps.product.models import Producto

from .models import DetalleVenta, Pago, Venta


class VentaForm(forms.ModelForm):
    class Meta:
        model = Venta
        fields = ("sucursal", "cliente", "notas")
        widgets = {"notas": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["sucursal"].queryset = Sucursal.objects.filter(activa=True)
        self.fields["cliente"].queryset = Cliente.objects.filter(activo=True)
        self.fields["cliente"].required = False

        if user and user.sucursal_id and not self.initial.get("sucursal"):
            self.initial["sucursal"] = user.sucursal


class DetalleVentaForm(forms.ModelForm):
    producto = forms.ModelChoiceField(
        queryset=Producto.objects.filter(activo=True).select_related("impuesto"),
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
    precio_unitario = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0"),
        label="Precio unitario",
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
    )
    descuento = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0"),
        required=False,
        initial=Decimal("0"),
        label="Descuento",
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
    )

    class Meta:
        model = DetalleVenta
        fields = ("producto", "cantidad", "precio_unitario", "descuento")

    def clean(self):
        cleaned_data = super().clean()
        cantidad = cleaned_data.get("cantidad")
        precio = cleaned_data.get("precio_unitario")
        descuento = cleaned_data.get("descuento") or Decimal("0")

        if cantidad and precio is not None and descuento > cantidad * precio:
            raise forms.ValidationError("El descuento no puede superar el importe de la línea.")
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        if instance.producto_id:
            impuesto = instance.producto.impuesto
            instance.tasa_impuesto = impuesto.tasa if impuesto else Decimal("0")
            instance.impuesto_incluido = bool(impuesto and impuesto.incluido_en_precio)
            if not instance.descripcion:
                instance.descripcion = instance.producto.nombre

        if commit:
            instance.save()
            self.save_m2m()
        return instance


class BaseDetalleVentaFormSet(BaseInlineFormSet):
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
            raise forms.ValidationError("Agrega al menos un producto a la venta.")


DetalleVentaFormSet = inlineformset_factory(
    Venta,
    DetalleVenta,
    form=DetalleVentaForm,
    formset=BaseDetalleVentaFormSet,
    extra=5,
    can_delete=True,
)


class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ("metodo", "monto", "cambio", "referencia")
        widgets = {
            "monto": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "cambio": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
        }

    def __init__(self, *args, venta=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.venta = venta

    def clean_monto(self):
        monto = self.cleaned_data["monto"]
        if self.venta and monto > self.venta.saldo_pendiente:
            raise forms.ValidationError(
                f"El monto no puede superar el saldo pendiente (${self.venta.saldo_pendiente:.2f})."
            )
        return monto
