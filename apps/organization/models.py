from django.db import models
from django.utils.translation import gettext_lazy as _


class Sucursal(models.Model):
    """A physical store or point of sale.

    A small business can start with one branch, but inventory, sales and cash
    sessions are already modeled per branch so adding a second one does not
    require a schema change.
    """

    codigo = models.CharField(
        max_length=20,
        unique=True,
        verbose_name=_("código"),
        help_text=_("Identificador corto, por ejemplo MATRIZ o SUC-01."),
    )
    nombre = models.CharField(max_length=120, verbose_name=_("nombre"))
    direccion = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("dirección"),
    )
    telefono = models.CharField(
        max_length=20,
        blank=True,
        verbose_name=_("teléfono"),
    )
    correo = models.EmailField(blank=True, verbose_name=_("correo electrónico"))
    encargado = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("encargado"),
    )
    activa = models.BooleanField(default=True, verbose_name=_("activa"))
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creado en"))
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name=_("actualizado en"))

    class Meta:
        verbose_name = _("sucursal")
        verbose_name_plural = _("sucursales")
        ordering = ["nombre", "id"]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    def save(self, *args, **kwargs):
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
        super().save(*args, **kwargs)
