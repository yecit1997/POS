from django.contrib import admin

from .models import DetalleVenta, Pago, Venta


class DetalleVentaInline(admin.TabularInline):
    model = DetalleVenta
    extra = 1
    autocomplete_fields = ("producto",)
    readonly_fields = ("tasa_impuesto", "impuesto_incluido", "subtotal", "impuesto", "total")
    fields = (
        "producto",
        "descripcion",
        "cantidad",
        "precio_unitario",
        "descuento",
        "tasa_impuesto",
        "impuesto_incluido",
        "subtotal",
        "impuesto",
        "total",
    )


class PagoInline(admin.TabularInline):
    model = Pago
    extra = 1
    fields = ("metodo", "monto", "cambio", "referencia")


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = ("folio", "sucursal", "cliente", "usuario", "estado", "total", "creada_en")
    list_filter = ("estado", "sucursal", "creada_en")
    search_fields = ("folio", "cliente__nombre", "cliente__apellido", "usuario__correo")
    autocomplete_fields = ("sucursal", "cliente", "usuario")
    readonly_fields = ("folio", "subtotal", "impuestos", "total", "creada_en", "actualizado_en")
    date_hierarchy = "creada_en"
    list_select_related = ("sucursal", "cliente", "usuario")
    inlines = (DetalleVentaInline, PagoInline)
    fieldsets = (
        (
            "Venta",
            {"fields": ("folio", "sucursal", "cliente", "usuario", "estado", "notas")},
        ),
        ("Totales", {"fields": ("subtotal", "impuestos", "total")}),
        ("Fechas", {"fields": ("creada_en", "actualizado_en")}),
    )


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ("venta", "metodo", "monto", "cambio", "creado_en")
    list_filter = ("metodo", "creado_en")
    search_fields = ("venta__folio", "referencia")
    autocomplete_fields = ("venta",)
    date_hierarchy = "creado_en"
    list_select_related = ("venta",)
