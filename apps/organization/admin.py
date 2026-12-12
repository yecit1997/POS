from django.contrib import admin

from .models import Sucursal


@admin.register(Sucursal)
class SucursalAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "telefono", "encargado", "activa")
    list_filter = ("activa",)
    search_fields = ("codigo", "nombre", "encargado", "telefono")
    ordering = ("nombre",)
