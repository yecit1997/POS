from decimal import Decimal

from django import forms

from apps.organization.models import Sucursal

from .models import MovimientoCaja, SesionCaja


class SesionCajaForm(forms.ModelForm):
    class Meta:
        model = SesionCaja
        fields = ("sucursal", "monto_apertura", "notas")
        widgets = {
            "monto_apertura": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "notas": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["sucursal"].queryset = Sucursal.objects.filter(activa=True)

    def clean_sucursal(self):
        sucursal = self.cleaned_data["sucursal"]
        if SesionCaja.objects.filter(sucursal=sucursal, estado=SesionCaja.Estado.ABIERTA).exists():
            raise forms.ValidationError("Esta sucursal ya tiene una sesión de caja abierta.")
        return sucursal


class CerrarSesionForm(forms.Form):
    monto_contado = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0"),
        label="Monto contado en caja",
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
    )
    notas = forms.CharField(
        required=False,
        label="Notas de cierre",
        widget=forms.Textarea(attrs={"rows": 2}),
    )


class MovimientoCajaForm(forms.ModelForm):
    TIPOS_MANUALES = (
        MovimientoCaja.Tipo.INGRESO,
        MovimientoCaja.Tipo.RETIRO,
        MovimientoCaja.Tipo.GASTO,
    )

    tipo = forms.ChoiceField(
        choices=[(t.value, t.label) for t in TIPOS_MANUALES],
        label="Tipo de movimiento",
    )
    monto = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        label="Monto",
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
    )

    class Meta:
        model = MovimientoCaja
        fields = ("tipo", "monto", "descripcion")
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 2})}

    def save(self, commit=True):
        instance = super().save(commit=False)
        if instance.tipo in {
            MovimientoCaja.Tipo.RETIRO,
            MovimientoCaja.Tipo.GASTO,
        }:
            instance.monto = -abs(instance.monto)
        else:
            instance.monto = abs(instance.monto)

        if commit:
            instance.save()
            self.save_m2m()
        return instance
