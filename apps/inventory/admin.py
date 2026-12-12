from django.contrib import admin

from .models import Existencia, MovimientoInventario


@admin.register(Existencia)
class ExistenciaAdmin(admin.ModelAdmin):
    list_display = ("producto", "sucursal", "cantidad", "bajo_minimo", "actualizado_en")
    list_filter = ("sucursal", "producto__categoria")
    search_fields = ("producto__sku", "producto__nombre", "sucursal__nombre")
    autocomplete_fields = ("producto", "sucursal")
    list_select_related = ("producto", "sucursal")


@admin.register(MovimientoInventario)
class MovimientoInventarioAdmin(admin.ModelAdmin):
    list_display = (
        "creado_en",
        "producto",
        "sucursal",
        "tipo",
        "cantidad",
        "existencia_resultante",
        "usuario",
    )
    list_filter = ("tipo", "sucursal", "creado_en")
    search_fields = ("producto__sku", "producto__nombre", "referencia", "motivo")
    autocomplete_fields = ("producto", "sucursal", "usuario")
    readonly_fields = ("existencia_resultante", "creado_en")
    date_hierarchy = "creado_en"
    list_select_related = ("producto", "sucursal", "usuario")

    def has_change_permission(self, request, obj=None):
        # Movements are an immutable ledger; corrections are new adjustments.
        return False

    def has_delete_permission(self, request, obj=None):
        return False
