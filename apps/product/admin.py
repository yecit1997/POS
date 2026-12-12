from django.contrib import admin

from .models import Categoria, Impuesto, Producto, UnidadMedida


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "categoria_padre", "activa")
    list_filter = ("activa",)
    search_fields = ("nombre", "descripcion")
    autocomplete_fields = ("categoria_padre",)
    ordering = ("nombre",)


@admin.register(UnidadMedida)
class UnidadMedidaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "abreviatura", "activa")
    list_filter = ("activa",)
    search_fields = ("nombre", "abreviatura")


@admin.register(Impuesto)
class ImpuestoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "porcentaje", "incluido_en_precio", "activo")
    list_filter = ("incluido_en_precio", "activo")
    search_fields = ("nombre",)


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        "sku",
        "nombre",
        "categoria",
        "precio_venta",
        "costo",
        "margen_porcentaje",
        "activo",
    )
    list_filter = ("activo", "controlar_stock", "categoria", "impuesto")
    search_fields = ("sku", "codigo_barras", "nombre", "descripcion")
    autocomplete_fields = ("categoria", "unidad_medida", "impuesto")
    readonly_fields = ("creado_en", "actualizado_en", "margen_porcentaje", "precio_con_impuesto")
    fieldsets = (
        (
            "Identificación",
            {"fields": ("sku", "codigo_barras", "nombre", "descripcion", "imagen")},
        ),
        (
            "Clasificación",
            {"fields": ("categoria", "unidad_medida", "impuesto")},
        ),
        (
            "Precios e inventario",
            {
                "fields": (
                    "precio_venta",
                    "precio_con_impuesto",
                    "costo",
                    "margen_porcentaje",
                    "stock_minimo",
                    "controlar_stock",
                    "permite_venta_sin_stock",
                )
            },
        ),
        ("Estado", {"fields": ("activo", "creado_en", "actualizado_en")}),
    )
