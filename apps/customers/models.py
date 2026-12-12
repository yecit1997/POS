from django.db import models
from django.utils.translation import gettext_lazy as _


class Cliente(models.Model):
    """Customer that can be associated with a sale."""

    nombre = models.CharField(max_length=150, verbose_name=_("nombre"))
    apellido = models.CharField(max_length=150, blank=True, verbose_name=_("apellido"))
    documento_identidad = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        verbose_name=_("documento de identidad"),
    )
    telefono = models.CharField(
        max_length=20,
        blank=True,
        verbose_name=_("teléfono"),
    )
    correo = models.EmailField(blank=True, verbose_name=_("correo electrónico"))
    direccion = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("dirección"),
    )
    fecha_nacimiento = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("fecha de nacimiento"),
    )
    notas = models.TextField(blank=True, verbose_name=_("notas"))
    activo = models.BooleanField(default=True, verbose_name=_("activo"))
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creado en"))
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name=_("actualizado en"))

    class Meta:
        verbose_name = _("cliente")
        verbose_name_plural = _("clientes")
        ordering = ["nombre", "apellido", "id"]
        indexes = [
            models.Index(fields=["nombre", "apellido"], name="cliente_nombre_idx"),
            models.Index(fields=["telefono"], name="cliente_telefono_idx"),
        ]

    def __str__(self):
        return self.nombre_completo

    def save(self, *args, **kwargs):
        self.documento_identidad = (self.documento_identidad or "").strip() or None
        super().save(*args, **kwargs)

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}".strip()
