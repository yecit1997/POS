from django.contrib import admin

from .models import MovimientoCaja, SesionCaja


class MovimientoCajaInline(admin.TabularInline):
    model = MovimientoCaja
    extra = 1
    autocomplete_fields = ("venta", "usuario")
    fields = ("tipo", "monto", "venta", "descripcion", "usuario")


@admin.register(SesionCaja)
class SesionCajaAdmin(admin.ModelAdmin):
    list_display = (
        "sucursal",
        "abierta_por",
        "estado",
        "monto_apertura",
        "saldo_sistema",
        "abierta_en",
        "cerrada_en",
    )
    list_filter = ("estado", "sucursal", "abierta_en")
    search_fields = ("sucursal__nombre", "abierta_por__correo", "cerrada_por__correo")
    autocomplete_fields = ("sucursal", "abierta_por", "cerrada_por")
    readonly_fields = (
        "monto_cierre_sistema",
        "diferencia",
        "saldo_sistema",
        "total_movimientos",
        "abierta_en",
        "cerrada_en",
    )
    date_hierarchy = "abierta_en"
    list_select_related = ("sucursal", "abierta_por", "cerrada_por")
    inlines = (MovimientoCajaInline,)


@admin.register(MovimientoCaja)
class MovimientoCajaAdmin(admin.ModelAdmin):
    list_display = ("sesion_caja", "tipo", "monto", "venta", "usuario", "creado_en")
    list_filter = ("tipo", "creado_en")
    search_fields = ("sesion_caja__sucursal__nombre", "descripcion", "venta__folio")
    autocomplete_fields = ("sesion_caja", "venta", "usuario")
    date_hierarchy = "creado_en"
    list_select_related = ("sesion_caja", "venta", "usuario")
