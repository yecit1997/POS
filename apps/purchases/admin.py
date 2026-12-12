from django.contrib import admin

from .models import Compra, DetalleCompra, Proveedor


@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = ("nombre", "contacto", "telefono", "correo", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre", "rfc", "contacto", "telefono", "correo")


class DetalleCompraInline(admin.TabularInline):
    model = DetalleCompra
    extra = 1
    autocomplete_fields = ("producto",)
    readonly_fields = ("subtotal",)
    fields = ("producto", "cantidad", "costo_unitario", "subtotal")


@admin.register(Compra)
class CompraAdmin(admin.ModelAdmin):
    list_display = ("folio", "proveedor", "sucursal", "usuario", "estado", "total", "creada_en")
    list_filter = ("estado", "sucursal", "creada_en")
    search_fields = ("folio", "proveedor__nombre", "usuario__correo")
    autocomplete_fields = ("proveedor", "sucursal", "usuario")
    readonly_fields = ("folio", "subtotal", "total", "creada_en", "actualizado_en")
    date_hierarchy = "creada_en"
    list_select_related = ("proveedor", "sucursal", "usuario")
    inlines = (DetalleCompraInline,)
    fieldsets = (
        (
            "Compra",
            {"fields": ("folio", "proveedor", "sucursal", "usuario", "estado", "notas")},
        ),
        ("Totales", {"fields": ("subtotal", "total")}),
        ("Fechas", {"fields": ("creada_en", "actualizado_en")}),
    )
