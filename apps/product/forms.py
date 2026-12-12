from django import forms

from .models import Categoria, Impuesto, Producto, UnidadMedida


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = (
            "sku",
            "codigo_barras",
            "nombre",
            "descripcion",
            "categoria",
            "unidad_medida",
            "impuesto",
            "precio_venta",
            "costo",
            "stock_minimo",
            "controlar_stock",
            "permite_venta_sin_stock",
            "activo",
            "imagen",
        )
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 3}),
            "precio_venta": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "costo": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "stock_minimo": forms.NumberInput(attrs={"step": "0.001", "min": "0"}),
        }


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ("nombre", "descripcion", "categoria_padre", "activa")
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 3})}


class UnidadMedidaForm(forms.ModelForm):
    class Meta:
        model = UnidadMedida
        fields = ("nombre", "abreviatura", "activa")


class ImpuestoForm(forms.ModelForm):
    class Meta:
        model = Impuesto
        fields = ("nombre", "tasa", "incluido_en_precio", "activo")
        widgets = {
            "tasa": forms.NumberInput(attrs={"step": "0.0001", "min": "0", "max": "1"}),
        }
