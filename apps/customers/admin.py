from django.contrib import admin

from .models import Cliente


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = (
        "nombre_completo",
        "documento_identidad",
        "telefono",
        "correo",
        "activo",
    )
    list_filter = ("activo",)
    search_fields = (
        "nombre",
        "apellido",
        "documento_identidad",
        "telefono",
        "correo",
    )
    readonly_fields = ("creado_en", "actualizado_en")
