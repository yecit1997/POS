from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import UsuarioChangeForm, UsuarioCreationForm
from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    model = Usuario
    form = UsuarioChangeForm
    add_form = UsuarioCreationForm

    ordering = ("apellido", "nombre")
    list_display = (
        "correo",
        "nombre",
        "apellido",
        "rol",
        "estado",
        "is_staff",
        "last_login",
    )
    list_filter = ("rol", "estado", "is_staff", "is_superuser")
    search_fields = (
        "correo",
        "nombre",
        "apellido",
        "telefono",
        "codigo_empleado",
        "documento_identidad",
    )
    readonly_fields = ("last_login", "creado_en", "actualizado_en")
    date_hierarchy = "creado_en"
    filter_horizontal = ("groups", "user_permissions")

    fieldsets = (
        (None, {"fields": ("correo", "password")}),
        (
            "Datos personales",
            {
                "fields": (
                    "nombre",
                    "apellido",
                    "telefono",
                    "direccion",
                    "documento_identidad",
                    "foto",
                )
            },
        ),
        (
            "Datos laborales",
            {
                "fields": (
                    "codigo_empleado",
                    "rol",
                    "estado",
                    "fecha_ingreso",
                    "sucursal",
                    "debe_cambiar_password",
                    "notas",
                )
            },
        ),
        (
            "Baja",
            {
                "fields": (
                    "fecha_baja",
                    "motivo_baja",
                )
            },
        ),
        (
            "Permisos",
            {
                "fields": (
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Fechas", {"fields": ("last_login", "creado_en", "actualizado_en")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "correo",
                    "nombre",
                    "apellido",
                    "telefono",
                    "direccion",
                    "rol",
                    "estado",
                    "codigo_empleado",
                    "documento_identidad",
                    "fecha_ingreso",
                    "sucursal",
                    "foto",
                    "debe_cambiar_password",
                    "notas",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
