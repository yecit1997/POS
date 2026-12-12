from decimal import ROUND_HALF_UP, Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _

from apps.organization.models import Sucursal
from apps.product.models import Producto


def _money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Proveedor(models.Model):
    """Supplier used when restocking products."""

    nombre = models.CharField(max_length=200, verbose_name=_("nombre o razón social"))
    rfc = models.CharField(max_length=13, blank=True, verbose_name=_("RFC"))
    contacto = models.CharField(max_length=150, blank=True, verbose_name=_("contacto"))
    telefono = models.CharField(max_length=20, blank=True, verbose_name=_("teléfono"))
    correo = models.EmailField(blank=True, verbose_name=_("correo electrónico"))
    direccion = models.CharField(max_length=255, blank=True, verbose_name=_("dirección"))
    notas = models.TextField(blank=True, verbose_name=_("notas"))
    activo = models.BooleanField(default=True, verbose_name=_("activo"))
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creado en"))
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name=_("actualizado en"))

    class Meta:
        verbose_name = _("proveedor")
        verbose_name_plural = _("proveedores")
        ordering = ["nombre", "id"]
        indexes = [
            models.Index(fields=["nombre"], name="proveedor_nombre_idx"),
        ]

    def __str__(self):
        return self.nombre


class Compra(models.Model):
    """Purchase order / supplier invoice."""

    class Estado(models.TextChoices):
        BORRADOR = "borrador", _("Borrador")
        RECIBIDA = "recibida", _("Recibida")
        CANCELADA = "cancelada", _("Cancelada")

    folio = models.CharField(
        max_length=30,
        unique=True,
        blank=True,
        editable=False,
        verbose_name=_("folio"),
    )
    proveedor = models.ForeignKey(
        Proveedor,
        on_delete=models.PROTECT,
        related_name="compras",
        verbose_name=_("proveedor"),
    )
    sucursal = models.ForeignKey(
        Sucursal,
        on_delete=models.PROTECT,
        related_name="compras",
        verbose_name=_("sucursal"),
    )
    usuario = models.ForeignKey(
        "users.Usuario",
        on_delete=models.PROTECT,
        related_name="compras_registradas",
        verbose_name=_("registrada por"),
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.BORRADOR,
        verbose_name=_("estado"),
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("subtotal"),
    )
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("total"),
    )
    notas = models.TextField(blank=True, verbose_name=_("notas"))
    creada_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creada en"))
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name=_("actualizado en"))

    class Meta:
        verbose_name = _("compra")
        verbose_name_plural = _("compras")
        ordering = ["-creada_en", "-id"]
        indexes = [
            models.Index(fields=["sucursal", "-creada_en"], name="compra_suc_fecha_idx"),
            models.Index(fields=["estado"], name="compra_estado_idx"),
        ]

    def __str__(self):
        return self.folio or f"Compra {self.pk}"

    def save(self, *args, **kwargs):
        if not self.folio:
            super().save(*args, **kwargs)
            self.folio = f"C-{self.pk:08d}"
            super().save(update_fields=["folio"])
            return
        super().save(*args, **kwargs)

    def recalcular_totales(self, guardar=True):
        totales = self.detalles.aggregate(subtotal=Sum("subtotal"))
        self.subtotal = totales["subtotal"] or Decimal("0")
        self.total = self.subtotal

        if guardar and self.pk:
            self.save(update_fields=["subtotal", "total", "actualizado_en"])
        return self.total


class DetalleCompra(models.Model):
    compra = models.ForeignKey(
        Compra,
        on_delete=models.CASCADE,
        related_name="detalles",
        verbose_name=_("compra"),
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="detalles_compra",
        verbose_name=_("producto"),
    )
    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
        verbose_name=_("cantidad"),
    )
    costo_unitario = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("costo unitario"),
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("subtotal"),
    )

    class Meta:
        verbose_name = _("detalle de compra")
        verbose_name_plural = _("detalles de compra")
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0),
                name="detalle_compra_cantidad_gt_0",
            ),
            models.CheckConstraint(
                condition=models.Q(costo_unitario__gte=0),
                name="detalle_compra_costo_gte_0",
            ),
        ]

    def __str__(self):
        return f"{self.cantidad} x {self.producto}"

    def save(self, *args, **kwargs):
        self.subtotal = _money(
            (self.cantidad or Decimal("0")) * (self.costo_unitario or Decimal("0"))
        )
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = set(update_fields) | {"subtotal"}
        super().save(*args, **kwargs)

        if self.compra_id:
            self.compra.recalcular_totales()
        return None

    def delete(self, *args, **kwargs):
        compra = self.compra
        resultado = super().delete(*args, **kwargs)
        if compra.pk:
            compra.recalcular_totales()
        return resultado
